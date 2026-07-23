import { Component } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { Timetable } from '../../interfaces/timetable';
import { TimetableService } from '../../services/timetable.service';
import { CommonModule } from '@angular/common';
import { Proposal } from '../../interfaces/proposal';
import { TimetableModel } from '../../interfaces/timetable-model';
import { ProposalModel } from '../../interfaces/proposal-model';
import { proposalModelToProposal, proposalToProposalModel } from '../../utils';

@Component({
  selector: 'app-timetables',
  imports: [
    RouterOutlet,
    CommonModule,
  ],
  templateUrl: './timetables.component.html',
  styleUrl: './timetables.component.css'
})
export class TimetablesComponent {
  timetables: Timetable[] = [];

  timetableTimeUsedStats: {
    summary: string,
    tooltip: string,
  }[] = []

  isLoading: boolean = true;

  constructor(private timetableService: TimetableService, public router: Router) { }

  ngOnInit() {
    this.loadTimetables();
  }

  loadTimetables(): void {
    this.isLoading = true;
    this.timetableService.getTimetables().subscribe({
      next: (timetableData: TimetableModel[]) => {
        this.timetables = []; // Clear timetables list
        for (const td of timetableData) {
          const proposals: Proposal[] = td.proposals
            .map(proposalModelToProposal);

          const newTimetable = {
            id: Number(td.id), // Convert the ID to a number
            name: td.name,
            start_date: new Date(td.start_date),
            end_date: new Date(td.end_date),
            proposals: proposals,
            scheduling_method: td.scheduling_method || "genetic_algorithm",
            maintenance_on: td.maintenance_on,
          };

          this.timetables.push(newTimetable);
          this.timetableTimeUsedStats.push(this.GetTimeUsedStats(newTimetable))
        }
        this.isLoading = false;
      },
      error: (error) => {
        console.error('Error loading timetables:', error);
      }
    });
  }

  deleteTimetable(timetableId: number): void {
    this.timetableService.deleteTimetable(timetableId).subscribe({
      next: (timetableModel: TimetableModel) => {
        //console.log(`Timetable ${timetableId} deleted successfully.`);
        this.loadTimetables();
      },
      error: (error: Error) => {
        console.error(error);
      }
    });
  }

  renameTimetable(timetableId: number): void {
    const name = window.prompt('Enter new name for timetable:');
    if (!name)
      return
    this.timetableService.renameTimetable(timetableId, name).subscribe({
      next: (timetableModel: TimetableModel) => {
        console.log(`Timetable ${timetableId} renamed successfully.`)
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        console.error(error);
        this.isLoading = false;
      },
    })
  }

  addObservationsToTimetable(timetableId: number): void {
    const timetable = this.timetables.find(t => t.id == timetableId);
    if (!timetable) {
      console.error(`Timetable with ID ${timetableId} not found.`);
      return;
    }
    const timetablesModel: TimetableModel = {
      id: timetable.id,
      name: timetable.name,
      start_date: timetable.start_date.toISOString().slice(0, 10),
      end_date: timetable.end_date.toISOString().slice(0, 10),
      maintenance_on: timetable.maintenance_on,
      proposals: timetable.proposals.map(p => proposalToProposalModel(p)),
      scheduling_method: timetable.scheduling_method,
    };
    this.isLoading = true;
    this.timetableService.addObservationsToTimetable(timetablesModel).subscribe({
      next: (timetableModel: TimetableModel) => {
        console.log(`Timetable ${timetableId} updated successfully.`);
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        console.error(error);
        this.isLoading = false;
      }
    });
  }

  rerunTimetable(timetableId: number): void {
    const timetable = this.timetables.find(t => t.id == timetableId);
    if (!timetable) {
      console.error(`Timetable with ID ${timetableId} not found.`);
      return;
    }
    const timetablesModel: TimetableModel = {
      id: timetable.id,
      name: timetable.name,
      start_date: timetable.start_date.toISOString().slice(0, 10),
      end_date: timetable.end_date.toISOString().slice(0, 10),
      maintenance_on: timetable.maintenance_on,
      proposals: timetable.proposals.map(p => proposalToProposalModel(p)),
      scheduling_method: timetable.scheduling_method,
    };
    this.isLoading = true;
    this.timetableService.rerunTimetable(timetablesModel).subscribe({
      next: (timetableModel: TimetableModel) => {
        console.log(`Timetable ${timetableId} updated successfully.`);
        this.loadTimetables();
        this.isLoading = false;
      },
      error: (error: Error) => {
        console.error(error);
        this.isLoading = false;
      }
    });
  }

  getScheduledProposalsCount(timetable: Timetable): number {
    return timetable.proposals.filter(p => p.scheduled_start_datetime != null).length;
  }

  GetTimeUsedStats(timetable: Timetable): { summary: string, tooltip: string } {

    
    let hoursTotal = (timetable.end_date.getTime() - timetable.start_date.getTime()) / 3600000 + 24;
    let daysTotal = hoursTotal / 24;
    const numMaintenancePeriods = Math.floor(daysTotal / 7) + (timetable.start_date.getDay() <= 3 && timetable.end_date.getDay() > 3 ? 1 : 0);


    let observingTime = 0;
    let buildTime = 0;
    timetable.proposals.forEach(obs => {
      if (obs.scheduled_start_datetime) {
        observingTime += obs.simulated_duration;
        buildTime += obs.build_time;
      }

    });

    observingTime /= 3600;
    buildTime /= 3600;

    const usedTime = observingTime + buildTime;

    let availableTime = hoursTotal;
    if (timetable.maintenance_on) {
      availableTime -= 9 * numMaintenancePeriods;
    }

    return {
      summary: `${(usedTime / availableTime * 100).toFixed(2)}% `,
      tooltip: [
        "Usage Details:",
        `Observing: ${observingTime.toFixed(2)} hours`,
        `Building: ${buildTime.toFixed(2)} hours`,
        `Maintenance: ${(timetable.maintenance_on) ? numMaintenancePeriods * 9 : 0} hours`,
        `Unused: ${(availableTime - observingTime - buildTime).toFixed(2)} hours`,
        "================================",
        `Total: ${hoursTotal.toFixed(2)} hours`
      ].join("\n"),
    };
  }
}
