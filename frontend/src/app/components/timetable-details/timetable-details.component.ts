import { Component, OnInit, ChangeDetectionStrategy, TemplateRef, ViewChild } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { NgbModal, NgbModalRef, NgbToast } from '@ng-bootstrap/ng-bootstrap';
import { Subscription, catchError, finalize, from, map, mergeMap, of, toArray } from 'rxjs';
import { CalendarComponent } from '../calendar/calendar.component';
import { ActivatedRoute, ParamMap, RouterLink } from '@angular/router';
import { Timetable } from '../../interfaces/timetable';
import { TimetableService } from '../../services/timetable.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { Proposal, proposalsToCSV } from '../../interfaces/proposal';
import { ProposalModel } from '../../interfaces/proposal-model';
import { CommonModule } from '@angular/common';
import { proposalModelToProposal, unavailableTimeModelToUnavailableTime } from '../../utils';
import { BarChartComponent } from '../bar-chart/bar-chart.component';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../services/auth.service';
import { User } from '../../interfaces/user';
import { UnscheduledReason, UnscheduledReasons, unscheduledReasonMessage } from '../../interfaces/unscheduled-reason';

@Component({
  selector: 'app-timetable-details',
  imports: [
    CommonModule,
    BarChartComponent,
    CalendarComponent,
    RouterLink,
    NgbToast,
  ],
  templateUrl: './timetable-details.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './timetable-details.component.css'
})
export class TimetableDetailsComponent implements OnInit{
  id: number = 0;
  isLoading: boolean = true;
  timetable?: Timetable;
  activeTab: 'calendar' | 'lst-utilization' = 'calendar';
  unscheduledProposals: Record<string, Proposal[]> = {};
  numUnscheduledProposals: number = 0;
  calendarLegend: {
    key: string;
    label: string;
    color?: string;
    borderWidth: number;
    backgroundImage?: string;
    icon?: string;
  }[] = [];
  calendarEvents: any[] = [];
  proposals: Proposal[] = [];

  selectedUnscheduledProposal: string | null = null;
  unscheduledReasons: UnscheduledReasons | null = null;
  private unscheduledReasonsRequest?: Subscription;

  canExport = false;
  selectedObservation: Proposal | null = null;
  exportingObservationIds = new Set<number>();
  exportResults: { id: number; message: string; success: boolean }[] = [];
  private nextToastId = 0;

  selectionMode = false;
  selectedIds = new Set<number>();
  selectedObservations: Proposal[] = [];
  failedExports = new Map<number, string>();
  exportingBatch = false;

  @ViewChild(CalendarComponent) calendar?: CalendarComponent;

  constructor(
    private route: ActivatedRoute,
    private timetableService: TimetableService,
    private authService: AuthService,
    private modalService: NgbModal,
  ) {}

  ngOnInit(): void {
    this.authService.getCurrentUser().subscribe(
      (user: User) => this.canExport = this.authService.canExportObservation(user)
    );

    this.route.paramMap.subscribe({
      next: (params: ParamMap) => {
        this.id = Number(params.get('id'));
        this.loadTimetable();
      },
      error: (error: Error) => {
        console.log(error);
      }
    });
  }

loadTimetable(): void {
  this.setSelectionMode(false);
  this.unscheduledReasonsRequest?.unsubscribe();
  this.unscheduledReasons = null;
  this.unscheduledProposals = {};
  this.numUnscheduledProposals = 0;
  this.timetableService.getTimetable(this.id).subscribe({
    next: (timetableModel: TimetableModel) => {

      const proposals: Proposal[] = [];
      const events: any[] = [];
      const map = new Map<string, any>();

       // ---------- UNAVAILABLE TIMES ----------
      if (timetableModel.unavailable_times.length > 0) {
        timetableModel.unavailable_times.forEach((unavailableTimeModel) => {
          const unavailableTime = unavailableTimeModelToUnavailableTime(unavailableTimeModel);
          events.push({
            id: `unavailable-${unavailableTime.start_datetime.toISOString()}-${unavailableTime.end_datetime.toISOString()}`,
            title: unavailableTime.label || "Unavailable",
            start: unavailableTime.start_datetime.toISOString(),
            end: unavailableTime.end_datetime.toISOString(),
            backgroundColor: "#5C4033",
            borderColor: "#5C4033",
            textColor: "#ffffff",
            allDay: false,
          });
        });
      }


      timetableModel.proposals.forEach((proposalModel: ProposalModel) => {
        let proposal: Proposal = proposalModelToProposal(proposalModel);
        proposals.push(proposal);
        if(!proposal.scheduled_start_datetime) {
          this.numUnscheduledProposals += 1;
          if (this.unscheduledProposals[proposal.proposal_id])
            this.unscheduledProposals[proposal.proposal_id].push(proposal);
          else
            this.unscheduledProposals[proposal.proposal_id] = [proposal];
        }

        // Skip unscheduled
        if (!proposalModel.scheduled_start_datetime) return;

        const scheduledStart = new Date(proposalModel.scheduled_start_datetime);
        const scheduledEnd = new Date(scheduledStart);
        scheduledEnd.setSeconds(
          scheduledEnd.getSeconds() + Number(proposalModel.simulated_duration)
        );

        const preferredDatesMarker =
          proposalModel.preferred_dates_start_date?.length > 0 ? "⭐ " : "";

        const isNight =
          proposalModel.night_obs?.toLowerCase() === "yes";

        const avoidSunrise =
          proposalModel.avoid_sunrise_sunset?.toLowerCase() === "yes";

        // ---------- COLOR LOGIC ----------
        let backgroundColor = "#ffa400";
        let textColor = "#000000";
        let legendKey = "day";
        let legendLabel = "Anytime Observation";

        if (isNight) {
          backgroundColor = "#0000a3";
          textColor = "#ffffff";
          legendKey = "night";
          legendLabel = "Night Observation";
        }

        const borderColor = avoidSunrise ? "#ff0000" : backgroundColor;

        // Preparation order: build -> phase-up -> observation.
        const phaseUpDuration = proposal.phase_up_time;
        const phaseUpStart = new Date(scheduledStart.getTime() - phaseUpDuration * 1000);

        // ---------- BUILD BLOCK ----------
        if (proposalModel.build_time && Number(proposalModel.build_time) > 0) {

          const buildDuration = Number(proposalModel.build_time);
          const buildStart = new Date(phaseUpStart.getTime() - buildDuration * 1000);

          events.push({
            id: `build-${proposalModel.id}`,   // ✅ unique ID
            start: buildStart.toISOString(),
            end: phaseUpStart.toISOString(),
            backgroundColor: "#808080",
            borderColor: "#808080",
            textColor: "#ffffff",
            allDay: false,
            extendedProps: {
              isBuildBlock: true,
              buildColor: "#808080"
            }
          });
        }

        // ---------- PHASE-UP BLOCK ----------
        if (phaseUpDuration > 0) {
          events.push({
            id: `phase-up-${proposalModel.id}`,
            start: phaseUpStart.toISOString(),
            end: scheduledStart.toISOString(),
            backgroundColor: "#198754",
            borderColor: "#198754",
            textColor: "#ffffff",
            allDay: false,
            extendedProps: {
              legendKey: "phase-up",
              legendLabel: "Phase-up Block",
              labelColor: "#198754"
            }
          });
        }

        const centerFreqDetails: string[] = [];
        if (proposalModel.instrument_center_freq) {
          centerFreqDetails.push(
            `Center Frequency: ${proposalModel.instrument_center_freq} MHz`
          );
        }

        const preferredDates: string[] = [];
        for (let i = 0; i < proposalModel.preferred_dates_start_date.length; i++) {
          const start = proposalModel.preferred_dates_start_date[i].substring(0, 10);
          const end = proposalModel.preferred_dates_end_date[i].substring(0, 10);
          preferredDates.push(`${start} - ${end}`);
        }

        // ---------- MAIN PUSH ----------
        events.push({
          id: `proposal-${proposalModel.id}`,
          title: `${preferredDatesMarker}${proposalModel.proposal_id}`,
          start: scheduledStart.toISOString(),
          end: scheduledEnd.toISOString(),
          details: [
            `Description: ${proposalModel.description}`,
            `Owner Email: ${proposalModel.owner_email}`,
            `Instrument Product: ${proposalModel.instrument_product}`,
            `Integration Time: ${Number(proposalModel.instrument_integration_time)} seconds`,
            `Band: ${proposalModel.instrument_band}`,
          ].concat(centerFreqDetails, [
            `Pool Resources: ${proposalModel.instrument_pool_resources}`,
            `LST Start: ${proposalModel.lst_start}`,
            `LST Start End: ${proposalModel.lst_start_end}`,
            `Night Obs: ${proposalModel.night_obs}`,
            `Avoid Sunrise/Sunset: ${proposalModel.avoid_sunrise_sunset}`,
            `Minimum Antennas: ${proposalModel.minimum_antennas}`,
            `General Comments: ${proposalModel.general_comments}`,
            `Simulated Duration: ${(Number(proposalModel.simulated_duration) / 3600).toFixed(2)} hours`,
            `Preferred Dates: ${preferredDates.join("\n")}`,
            `Build Time: ${proposalModel.build_time}`,
            `Phase-up Time: ${phaseUpDuration} seconds`,
          ]),
          backgroundColor,
          borderColor,
          textColor,
          allDay: false,
          extendedProps: {
            legendKey,
            legendLabel,
            labelColor: backgroundColor,
            avoidSunrise,
            avoidColor: "#ff0000",
            preferredDates: proposalModel.preferred_dates_start_date?.length > 0,
            observationId: proposal.id,
          }
        });

      });

      // ---------- LEGEND ----------

      events.forEach(event => {
        const props = event.extendedProps;

        if (props?.legendKey && !map.has(props.legendKey)) {
          map.set(props.legendKey, {
            key: props.legendKey,
            label: props.legendLabel,
            color: props.labelColor
          });
        }

        if (props?.isBuildBlock && !map.has("build")) {
          map.set("build", {
            key: "build",
            label: "Build Block",
            color: props.buildColor
          });
        }

        if (props?.avoidSunrise && !map.has("avoid")) {
          map.set("avoid", {
            key: "avoid",
            label: "Avoid Sunrise/Sunset",
            color: props.avoidColor
          });
        }

        if (props?.preferredDates && !map.has("preferredDates")) {
          map.set("preferredDates", {
            key: "preferredDates",
            label: "Has preferred dates",
            icon: "⭐",
            color: null
          });
        }
      });
      this.calendarLegend = Array.from(map.values());

      this.timetable = {
        id: Number(timetableModel.id),
        name: timetableModel.name,
        start_date: new Date(timetableModel.start_date),
        end_date: new Date(timetableModel.end_date),
        is_public: timetableModel.is_public,
        unavailable_times: timetableModel.unavailable_times.map(unavailableTimeModelToUnavailableTime),
        proposals: proposals,
        scheduling_method: timetableModel.scheduling_method,
        status: timetableModel.status,
      };
      this.calendarEvents = events;
      this.proposals = proposals;
      this.isLoading = false;

      // ---------- DOWNLOAD UNSCHEDULED AS CSV ----------

      var csvString = proposalsToCSV(Object.values(this.unscheduledProposals).flat())

      const csvFileBlob = new Blob([csvString], { type: 'text/plain' });
      const url = window.URL.createObjectURL(csvFileBlob);

      const csvButton = document.getElementById("download-unscheduled-as-csv-button") as HTMLAnchorElement;
      csvButton.href = url;
      csvButton.download = (timetableModel.name == "Auto-scheduled Timetable" ? `timetable_${timetableModel.id}` : timetableModel.name) + "_unscheduled.csv";

    },
    error: (error: Error) => {
      if (!environment.production) {
        console.error( error);
      }
    }
  });
  }

  toggleUnscheduledProposal(proposalId: string): void {
    if (this.selectedUnscheduledProposal === proposalId)
      this.selectedUnscheduledProposal = null;
    else
      this.selectedUnscheduledProposal = proposalId;
  }

  showUnscheduledReasons(observation: Proposal): void {
    this.unscheduledReasonsRequest?.unsubscribe();
    if (this.unscheduledReasons?.observation.id === observation.id) {
      this.unscheduledReasons = null;
      return;
    }

    const outsideTimetable = {
      reason: UnscheduledReason.OUTSIDE_TIMETABLE,
      message: unscheduledReasonMessage(UnscheduledReason.OUTSIDE_TIMETABLE, null),
    };
    const timetableEnd = new Date(this.timetable!.end_date.getTime() + 24 * 60 * 60 * 1000);

    this.unscheduledReasonsRequest = this.timetableService.getUnscheduledReasons(this.id, observation.id).subscribe({
      next: (response) => this.unscheduledReasons = {
        observation,
        startWindows: response.start_windows.map(window => ({ start: new Date(window.start_datetime), end: new Date(window.end_datetime) })),
        ranges: [
          { ...outsideTimetable, start: new Date(-8.64e15), end: this.timetable!.start_date },
          ...response.reasons.map(range => {
            const related = this.proposals.find(p => String(p.id) === range.related_observation_id);
            return {
              reason: range.reason,
              start: new Date(range.start_datetime),
              end: new Date(range.end_datetime),
              message: unscheduledReasonMessage(range.reason, related ? `${related.proposal_id}: ${related.description}` : null),
            };
          }),
          { ...outsideTimetable, start: timetableEnd, end: new Date(8.64e15) },
        ],
      },
      error: (error: HttpErrorResponse) => {
        console.error('Loading unscheduled reasons failed: ', error);
        this.exportResults.push({ id: this.nextToastId++, message: `Failed to load reasons for "${observation.id}": ${error.error?.detail ?? 'Unknown error'}`, success: false });
      }
    });
  }

  openObservationModal(content: TemplateRef<any>, observationId: number): void {
    const observation = this.proposals.find(p => p.id === observationId);
    if (!observation) {
      return;
    }

    this.selectedObservation = observation;
    this.modalService.open(content, { size: 'lg', scrollable: true });
  }

  exportObservationToOPT(observation: Proposal): void {
    if (this.exportingObservationIds.has(observation.id)) {
      return;
    }

    this.exportingObservationIds.add(observation.id);
    this.timetableService.exportObservationToOPT(this.id, observation.id).pipe(
      finalize(() => this.exportingObservationIds.delete(observation.id))
    ).subscribe({
      next: () => this.exportResults.push({ id: this.nextToastId++, message: `Exported "${observation.id}: ${observation.description}" to OPT`, success: true }),
      error: (error: HttpErrorResponse) => {
        console.error('OPT export failed: ', error);
        this.exportResults.push({ id: this.nextToastId++, message: `Failed to export "${observation.id}": ${error.error?.detail ?? 'Unknown error'}`, success: false });
      }
    })
  }

  setSelectionMode(enabled: boolean): void {
    if (this.exportingBatch) {
      return;
    }
    this.selectionMode = enabled;
    if (enabled) {
      this.unscheduledReasonsRequest?.unsubscribe();
      this.unscheduledReasons = null;
    } else {
      this.clearSelection();
    }
  }

  setActiveTab(tab: 'calendar' | 'lst-utilization'): void {
    if (this.exportingBatch) {
      return;
    }
    this.activeTab = tab;
    if (tab !== 'calendar') {
      this.setSelectionMode(false);
    }
  }

  toggleObservationSelected(observationId: number): void {
    if (this.exportingBatch) {
      return;
    }
    const selected = new Set(this.selectedIds);
    if (selected.has(observationId)) {
      selected.delete(observationId);
      if (this.failedExports.has(observationId)) {
        this.failedExports = new Map([...this.failedExports].filter(([id]) => id !== observationId));
      }
    } else {
      selected.add(observationId);
    }
    this.setSelectedIds(selected);
  }

  addObservationsToSelection(observationIds: number[]): void {
    if (this.exportingBatch) {
      return;
    }
    this.setSelectedIds(new Set([...this.selectedIds, ...observationIds]));
  }

  clearSelection(): void {
    this.setSelectedIds(new Set());
    this.failedExports = new Map();
  }

  private setSelectedIds(selectedIds: Set<number>): void {
    this.selectedIds = selectedIds;
    this.selectedObservations = this.proposals
      .filter(p => selectedIds.has(p.id) && p.scheduled_start_datetime)
      .sort((a, b) => a.scheduled_start_datetime!.getTime() - b.scheduled_start_datetime!.getTime());
  }

  goToObservation(observation: Proposal): void {
    if (observation.scheduled_start_datetime) {
      this.calendar?.goToDate(observation.scheduled_start_datetime);
    }
  }

  openExportSelectedModal(content: TemplateRef<any>): void {
    this.modalService.open(content, { beforeDismiss: () => !this.exportingBatch });
  }

  exportSelectedToOPT(modal: NgbModalRef): void {
    if (this.exportingBatch || this.selectedObservations.length === 0) {
      return;
    }

    this.exportingBatch = true;
    // Capped concurrency: each request makes the backend load the whole timetable.
    from(this.selectedObservations).pipe(
      mergeMap(observation => this.timetableService.exportObservationToOPT(this.id, observation.id).pipe(
        map(() => ({ id: observation.id, success: true, detail: '' })),
        catchError((error: HttpErrorResponse) => {
          console.error('OPT export failed: ', error);
          return of({ id: observation.id, success: false, detail: error.error?.detail ?? 'Unknown error' });
        })
      ), 4),
      toArray(),
      finalize(() => this.exportingBatch = false),
    ).subscribe(results => {
      const succeeded = results.filter(r => r.success);
      const failed = results.filter(r => !r.success);

      this.setSelectedIds(new Set([...this.selectedIds].filter(id => !succeeded.some(r => r.id === id))));
      this.failedExports = new Map(failed.map(r => [r.id, r.detail]));

      if (succeeded.length > 0) {
        this.exportResults.push({ id: this.nextToastId++, message: `Exported ${succeeded.length} of ${results.length} observations to OPT`, success: true });
      }
      if (failed.length > 0) {
        this.exportResults.push({ id: this.nextToastId++, message: `Failed to export ${failed.length} of ${results.length} observations. See the sidebar for details.`, success: false });
      }
      modal.close();
    });
  }

  removeExportResult(id: number): void {
    this.exportResults = this.exportResults.filter(r => r.id !== id);
  }

}
