import { Component, OnDestroy, OnInit, TemplateRef, ChangeDetectionStrategy } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { Timetable } from '../../interfaces/timetable';
import { TimetableService } from '../../services/timetable.service';
import { CommonModule } from '@angular/common';
import { Proposal } from '../../interfaces/proposal';
import { TimetableModel } from '../../interfaces/timetable-model';
import { getProposalSchedulability, proposalModelToProposal, proposalToProposalModel, unavailableTimeToUnavailableTimeModel, parseUtcDateTime, parseProposalCsv } from '../../utils';
import { NgbModal, NgbToast } from '@ng-bootstrap/ng-bootstrap';
import { interval, Subscription, finalize } from 'rxjs';
import { AuthService } from '../../services/auth.service';
import { User } from '../../interfaces/user';
import { environment } from '../../../environments/environment';

interface Stats{ 
  summary: string;
  tooltip: string 
}

@Component({
  selector: 'app-timetables',
  imports: [
    RouterOutlet,
    CommonModule,
    NgbToast,
  ],
  templateUrl: './timetables.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './timetables.component.css'
})
export class TimetablesComponent implements OnInit, OnDestroy {
  timetables: Timetable[] = [];

  timetableStats: Record<string, Stats>[] = [];
  isLoading: boolean = true;
  selectedTimetable: Timetable | null = null;
  viewedInfoKeys = this.loadViewedInfoKeys();
  canCreate = false;
  canUpdate = false;
  canDelete = false;
  canExport = false;
  exportingTimetableIds = new Set<number>();
  exportResults: { id: number; message: string; success: boolean }[] = [];
  private nextToastId = 0;
  fullName: string = '';  

  private pollSub?: Subscription;
  csvError: string = '';
  csvErrorTimetableId: Timetable['id'] | null = null;

  constructor(
    private timetableService: TimetableService,
    public router: Router,
    private modalService: NgbModal,
    private authService: AuthService,
  ) { }

  ngOnInit() {
    this.authService.getCurrentUser().subscribe(
      (user: User) => {
        this.canCreate = this.authService.canCreateTimetable(user);
        this.canUpdate = this.authService.canUpdateTimetable(user);
        this.canDelete = this.authService.canDeleteTimetable(user);
        this.canExport = this.authService.canExportTimetable(user);
        const fullName = [user.first_name, user.last_name]
          .filter(Boolean)
          .join(' ');
        this.fullName = user.name
          || fullName
          || user.username
          || user.email
          || '';
      }
    );
    this.loadTimetables();
    this.startPolling();
  }

  ngOnDestroy(): void {
    this.pollSub?.unsubscribe();
  }

  copyToClipboard(text?: string): void {
    navigator.clipboard.writeText(text || 'No additional information provided').then(
      () => alert('Copied to clipboard!'),
      (error) => {
        if (!environment.production) {
          console.error('Failed to copy to clipboard:', error);
        }
        alert('Failed to copy to clipboard');
      }
    );
  }

  private startPolling(): void {
    this.pollSub = interval(4000).subscribe(() => {
      if (this.timetables.some(t => t.status === 'pending')) {
        this.reloadTimetables();
      }
    });
  }

  loadTimetables(): void {
    this.isLoading = true;
    this.reloadTimetables();
  }

  reloadTimetables(): void {
    this.timetableService.getTimetables().subscribe({
      next: (timetableData: TimetableModel[]) => {
        this.timetables = []; 
        this.timetableStats = [];

        for (const td of timetableData) {
          const proposals: Proposal[] = td.proposals.map(proposalModelToProposal);

          const newTimetable = {
            id: Number(td.id),
            name: td.name,
            start_date: new Date(td.start_date),
            end_date: new Date(td.end_date),
            proposals: proposals,
            is_public: td.is_public,
            scheduling_method: td.scheduling_method || "genetic_algorithm",
            unavailable_times: td.unavailable_times.map(ut => ({
              start_datetime: new Date(ut.start_datetime),
              end_datetime: new Date(ut.end_datetime),
              label: ut.label || ''
            })),
            created_by: td.created_by,
            csv_filename: td.csv_filename,
            date_created: td.date_created,
            date_modified: td.date_modified,
            status: td.status || "pending",
            info: td.info,
          };

          this.timetables.push(newTimetable);
          
          // Populate the unified stats dictionary
          this.timetableStats.push(this.getTimetableStats(newTimetable));
        }
        this.isLoading = false;
      },
      error: (error) => {
        if (!environment.production) {
          console.error('Error loading timetables:', error);
        }
      }
    });
  }

  deleteTimetable(timetableId: number): void {
    this.timetableService.deleteTimetable(timetableId).subscribe({
      next: (timetableModel: TimetableModel) => {
        this.loadTimetables();
      },
      error: (error: Error) => {
        if (!environment.production) {
          console.error(error);
        }

      }
    });
  }

  openInfoDialog(
    content: TemplateRef<any>,
    timetable: Timetable,
    trigger: HTMLButtonElement
  ): void {
    this.selectedTimetable = timetable;
    this.viewedInfoKeys.add(this.infoKey(timetable));
    try {
      localStorage.setItem('viewedTimetableInfo', JSON.stringify([...this.viewedInfoKeys]));
    } catch {}

    trigger.blur();

    const modalRef = this.modalService.open(content, {
      centered: true
    });

    modalRef.hidden.subscribe(() => {
      if (trigger.isConnected) {
        trigger.focus();
      }
    });
}

  infoKey(timetable: Timetable): string {
    return `${timetable.id}:${timetable.info ?? ''}`;
  }

  private loadViewedInfoKeys(): Set<string> {
    try {
      return new Set(JSON.parse(localStorage.getItem('viewedTimetableInfo') ?? '[]'));
    } catch {
      return new Set();
    }
  }

  /** Formats a UTC "YYYY-MM-DD HH:MM:SS" timestamp for display in the viewer's local time. */
  formatDateTime(value?: string): string {
    const date = parseUtcDateTime(value);
    return date ? date.toLocaleString('en-ZA', {timeZoneName: "short"}) : '-';
  }

  renameTimetable(timetableId: number): void {
    const name = window.prompt('Enter new name for timetable:');
    if (!name)
      return
    this.timetableService.renameTimetable(timetableId, name).subscribe({
      next: (timetableModel: TimetableModel) => {
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        if (!environment.production) {
          console.error(error);
        }
        this.isLoading = false;
      },
    })
  }

  exportTimetableToOPT(timetable: Timetable): void {
    if (this.exportingTimetableIds.has(timetable.id)) {
      return;
    }

    this.exportingTimetableIds.add(timetable.id);
    this.timetableService.exportTimetableToOPT(timetable.id).pipe(
      finalize(() => this.exportingTimetableIds.delete(timetable.id))
    ).subscribe({
      next: () => this.exportResults.push({ id: this.nextToastId++, message: `Exported "${timetable.name}" to OPT`, success: true }),
      error: (error: HttpErrorResponse) => {
        console.error('OPT export failed: ', error);
        this.exportResults.push({ id: this.nextToastId++, message: `Failed to export "${timetable.name}": ${error.error?.detail ?? 'Unknown error'}`, success: false });
      }
    })
  }

  removeExportResult(id: number): void {
    this.exportResults = this.exportResults.filter(r => r.id !== id);
  }

  toggleVisibility(timetable: Timetable): void {
    const isPublic = timetable.is_public === 'Yes' ? 'No' : 'Yes';

    this.timetableService.updateTimetableVisibility(timetable.id, isPublic).subscribe({
      next: (updatedTimetable: TimetableModel) => {
        timetable.is_public = updatedTimetable.is_public;
      },
      error: (error: Error) => {
        if (!environment.production) {
          console.error(error);
        }
      },
    });
  }

  isCreator(createdBy?: string): boolean {
    return createdBy?.replace(/\s/g, '') === this.fullName.replace(/\s/g, '');
  }

  async handleAdditionalCsv(
    event: Event,
    timetableId: number
  ): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.csvErrorTimetableId = null;

    if (!file) {
      this.csvError = 'Please upload a CSV file.';
      return;
    }

    try {
      const proposals = await parseProposalCsv(file);
      this.addObservationsToTimetable(timetableId, proposals, file.name);
      this.addObservationsToTimetable(timetableId, proposals, file.name);
    } catch (error) {
      this.csvError = `${file.name}: ${
        error instanceof Error
          ? error.message
          : 'Failed to process CSV file.'}`;
          
      this.csvErrorTimetableId = timetableId;
      input.value = '';
    }
  }


  addObservationsToTimetable(
    timetableId: number,
    proposals: Proposal[],
    csvFilename: string,
  ): void {
    const timetable = this.timetables.find(t => t.id == timetableId);
    if (!timetable) {
        if (!environment.production) {
          console.error(`Timetable with ID ${timetableId} not found.`);
        }
      return;
    }
    const schedulableProposals = proposals.filter(proposal =>
      getProposalSchedulability(
        proposal,
        timetable.start_date,
        timetable.end_date,
      ).schedulable
    );
    if (schedulableProposals.length === 0) return;

    const timetablesModel: TimetableModel = {
      id: timetable.id,
      name: timetable.name,
      start_date: timetable.start_date.toISOString().slice(0, 10),
      end_date: timetable.end_date.toISOString().slice(0, 10),
      is_public: timetable.is_public,
      unavailable_times: timetable.unavailable_times.map(unavailableTimeToUnavailableTimeModel),
      proposals: [...timetable.proposals, ...schedulableProposals].map(p => proposalToProposalModel(p)),
      scheduling_method: timetable.scheduling_method,
      created_by: timetable.created_by,
      csv_filename: [timetable.csv_filename, csvFilename].filter(Boolean).join(', '),
      date_created: timetable.date_created,
      date_modified: timetable.date_modified,
      status: timetable.status,
    };
    this.isLoading = true;
    this.timetableService.addObservationsToTimetable(timetableId, timetablesModel, csvFilename).pipe(
      finalize(() => {
        this.isLoading = false;
      })
    ).subscribe({
      next: (updatedTimetable: TimetableModel) => {
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        if (!environment.production) {
          console.error(error);
        }
        this.isLoading = false;
      }
    });
  }

  rerunTimetable(timetableId: number): void {
    const timetable = this.timetables.find(t => t.id == timetableId);
    if (!timetable) {
      if (!environment.production) {
        console.error(`Timetable with ID ${timetableId} not found.`);
      }
      return;
    }
    const timetablesModel: TimetableModel = {
      id: timetable.id,
      name: timetable.name,
      start_date: timetable.start_date.toISOString().slice(0, 10),
      end_date: timetable.end_date.toISOString().slice(0, 10),
      is_public: timetable.is_public,
      unavailable_times: timetable.unavailable_times.map(unavailableTimeToUnavailableTimeModel),
      proposals: timetable.proposals.map(p => proposalToProposalModel(p)),
      scheduling_method: timetable.scheduling_method,
      created_by: timetable.created_by,
      csv_filename: timetable.csv_filename,
      date_created: timetable.date_created,
      date_modified: timetable.date_modified,
      status: timetable.status,
    };
    this.isLoading = true;
    this.timetableService.rerunTimetable(timetablesModel).subscribe({
      next: (timetableModel: TimetableModel) => {
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        if (!environment.production) {
          console.error(error);
        }
        this.isLoading = false;
      }
    });
  }

  getTimetableStats(timetable: Timetable): Record<string, Stats> {
    let hoursTotal = (timetable.end_date.getTime() - timetable.start_date.getTime()) / 3600000 + 24;

    let availableTime = hoursTotal;
    let unavailableTime = 0;
    for (const ut of timetable.unavailable_times) {
      const duration = (new Date(ut.end_datetime).getTime() - new Date(ut.start_datetime).getTime()) / 3600000;
      unavailableTime += duration;
    }
    availableTime -= unavailableTime;

    let observingTime = 0, buildTime = 0;
    let sciObservingTime = 0, sciBuildTime = 0;
    let scheduledTotal = 0, scheduledSci = 0, totalSci = 0;
    const totalProps = timetable.proposals.length;

    timetable.proposals.forEach((obs: Proposal) => {
      const isSci = obs.proposal_id && obs.proposal_id.startsWith('SCI-');
      if (isSci) {
        totalSci++;
      }

      if (obs.scheduled_start_datetime) {
        scheduledTotal++;
        observingTime += obs.simulated_duration;
        buildTime += obs.build_time;
        
        if (isSci) {
          scheduledSci++;
          sciObservingTime += obs.simulated_duration;
          sciBuildTime += obs.build_time;
        }
      }
    });

    observingTime /= 3600; buildTime /= 3600;
    sciObservingTime /= 3600; sciBuildTime /= 3600;

    const usedTime = observingTime + buildTime;
    const sciUsedTime = sciObservingTime;

    const totalSchedPercent = totalProps > 0 ? (scheduledTotal / totalProps * 100).toFixed(2) : '0.00';
    const totalTimePercent = availableTime > 0 ? (usedTime / availableTime * 100).toFixed(2) : '0.00';
    const sciSchedPercent = totalSci > 0 ? (scheduledSci / totalSci * 100).toFixed(2) : '0.00';
    const sciTimePercent = availableTime > 0 ? (sciUsedTime / availableTime * 100).toFixed(2) : '0.00';

    return {
      totalSched: {
        summary: `${scheduledTotal} / ${totalProps}`,
        tooltip: [
          "Equation: (Scheduled Obs / Total Obs) * 100",
          "================================",
          `Scheduled Obs: ${scheduledTotal}`,
          `Total Obs: ${totalProps}`,
          "================================",
          `Result: ${totalSchedPercent}%`
        ].join("\n")
      },
      totalTime: {
        summary: `${totalTimePercent}%`,
        tooltip: [
          "Equation: ((Obs Time + Build Time) / Total Available Time) * 100",
          "================================",
          `Observing Time: ${observingTime.toFixed(2)} hours`,
          `Building Time: ${buildTime.toFixed(2)} hours`,
          `Unavailable Time: ${unavailableTime.toFixed(2)} hours`,
          `Unused Time: ${(availableTime - usedTime).toFixed(2)} hours`,
          `Total Available Time (excl. unavailable): ${availableTime.toFixed(2)} hours`,
          "================================",
          `Result: ${totalTimePercent}%`
        ].join("\n")
      },
      sciSched: {
        summary: `${scheduledSci} / ${totalSci}`,
        tooltip: [
          "Equation: (Scheduled Sci Obs / Total Sci Obs) * 100",
          "================================",
          `Scheduled Sci Obs: ${scheduledSci}`,
          `Total Sci Obs: ${totalSci}`,
          "================================",
          `Result: ${sciSchedPercent}%`
        ].join("\n")
      },
      sciTime: {
        summary: `${sciTimePercent}%`,
        tooltip: [
          "Equation: (Sci Obs Time / Total Available Time) * 100",
          "================================",
          `Sci Observing Time: ${sciObservingTime.toFixed(2)} hours`,
          `Sci Building Time: ${sciBuildTime.toFixed(2)} hours`,
          `Total Available Time (excl. unavailable): ${availableTime.toFixed(2)} hours`,
          "================================",
          `Result: ${sciTimePercent}%`
        ].join("\n")
      }
    };
  }
}
