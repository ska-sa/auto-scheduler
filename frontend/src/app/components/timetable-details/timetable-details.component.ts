import { Component, OnInit } from '@angular/core';
import { CalendarComponent } from '../calendar/calendar.component';
import { ActivatedRoute, ParamMap } from '@angular/router';
import { Timetable } from '../../interfaces/timetable';
import { TimetableService } from '../../services/timetable.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { Proposal } from '../../interfaces/proposal';
import { ProposalModel } from '../../interfaces/proposal-model';
import { CommonModule } from '@angular/common';
import { eventsSignal, proposalsSignal } from '../../signal';
import { proposalModelToProposal } from '../../utils';

@Component({
  selector: 'app-timetable-details',
  imports: [
    CommonModule,
    CalendarComponent
  ],
  templateUrl: './timetable-details.component.html',
  styleUrl: './timetable-details.component.css'
})
export class TimetableDetailsComponent implements OnInit{
  id: number = 0;
  isLoading: boolean = true;
  timetable?: Timetable;
  calendarLegend: {
    key: string;
    label: string;
    color?: string;
    borderWidth: number;
    backgroundImage?: string;
    icon?: string; 
  }[] = [];

  constructor(private route: ActivatedRoute, private timetableService: TimetableService) {}

  ngOnInit(): void {
    this.route.paramMap.subscribe({
      next: (params: ParamMap) => {
        this.id = Number(params.get('id'));
      },
      error: (error: Error) => {
        console.log(error);
      }
    });
    this.loadTimetable();
  }

  loadTimetable(): void {

    this.timetableService.getTimetable(this.id).subscribe({
      next: (timetableModel: TimetableModel) => {
        let proposals: Proposal[] = [];
        let events: any[] = [];
        timetableModel.proposals.forEach((proposalModel: ProposalModel) => {
          proposals.push(proposalModelToProposal(proposalModel));

          // Skipping unscheduled proposals
          if (proposalModel.scheduled_start_datetime != "") {     
            let scheduledStartDatetime: Date = new Date(proposalModel.scheduled_start_datetime);
            let scheduledEndDatetime: Date = new Date(proposalModel.scheduled_start_datetime);
            scheduledEndDatetime.setSeconds(scheduledEndDatetime.getSeconds() + Number(proposalModel.simulated_duration));
            // appending proposals into calender events list.
            const backgroundColor = (proposalModel.night_obs.toLowerCase() == "yes") ? "#0000a3" : "#ffa400";
            const textColor = (proposalModel.night_obs.toLowerCase() == "yes") ? "#ffffff" : "#000000";
            const preferredDatesMarker = (proposalModel.preferred_dates_start_date.length > 0) ? "⭐ " : "";

            if (proposalModel.build_time && proposalModel.build_time > 0){
              const buildBlockDurationSeconds = Number(proposalModel.build_time);
              const buildBlockStartDatetime = new Date(scheduledStartDatetime);
              buildBlockStartDatetime.setSeconds(buildBlockStartDatetime.getSeconds() - buildBlockDurationSeconds);
              // Append build block event
              events.push({
                id: `build-block-${proposalModel.id}`,
                title: ` Build Block for ${proposalModel.proposal_id}`,
                start: buildBlockStartDatetime.toISOString(),
                end: scheduledStartDatetime.toISOString(),
                details: [
                  `Array Config: [${proposalModel.instrument_product},${proposalModel.instrument_center_freq},${proposalModel.instrument_integration_time},${proposalModel.instrument_band}]`,
                  `Resources: ${proposalModel.instrument_pool_resources}`,
                  `This is the build block before the proposal execution.`
                ],
                backgroundColor: "#808080",
                borderColor: "#808080",
                textColor: "#ffffff",
                allDay: false,
                extendedProps:{    
                  buildColor:  "#808080",
                  isBuildBlock: proposalModel.build_time > 0,

                },
              });
            }

            // Only want to display center frequency in the details if the observation has a center frequency, since some don't
            const center_freq_details: string[] = [];
            if (proposalModel.instrument_center_freq) {
              center_freq_details.push(`Center Frequency: ${proposalModel.instrument_center_freq} MHz`)
            }

            let preferred_dates: string[] = [];
            for (let i = 0; i < proposalModel.preferred_dates_start_date.length; ++i) {
              let start = proposalModel.preferred_dates_start_date[i].substring(0, 10);
              let end = proposalModel.preferred_dates_end_date[i].substring(0, 10);
              preferred_dates.push(`${start} - ${end}`);
            }

            events.push({
              id: proposalModel.id,
              title: ` ${preferredDatesMarker} ${proposalModel.proposal_id}`,
              start: scheduledStartDatetime.toISOString(),
              end: scheduledEndDatetime.toISOString(),
              details: [
                `Description: ${proposalModel.description}`,
                `Owner Email: ${proposalModel.owner_email}`,
                `Instrument Product: ${proposalModel.instrument_product}`,
                `Integration Time: ${Number(proposalModel.instrument_integration_time) } seconds`,
                `Band: ${proposalModel.instrument_band}`,
              ].concat(center_freq_details, [ // only displays center frequency if there is a center frequency
                `Pool Resources: ${proposalModel.instrument_pool_resources}`,
                `LST Start: ${proposalModel.lst_start}`,
                `LST Start End: ${proposalModel.lst_start_end}`,
                `Night Obs: ${proposalModel.night_obs}`,
                `Avoid Sunrise/Sunset: ${proposalModel.avoid_sunrise_sunset}`,
                `Minimum Antennas: ${proposalModel.minimum_antennas}`,
                `General Comments: ${proposalModel.general_comments}`,
                `Simulated Duration: ${(Number(proposalModel.simulated_duration) / (60 * 60)).toFixed(2)} hours`, // converting seconds to hours
                `Preferred Dates: ${preferred_dates.join('\n')}`,
                `Build time: ${proposalModel.build_time}`,

              ]),
              backgroundColor: backgroundColor,
              borderColor: (proposalModel.avoid_sunrise_sunset.toLocaleLowerCase() == "yes") ? "#ff0000" : backgroundColor,
              textColor: textColor,
              allDay: false,
              extendedProps: {
                //Legend info
                // Day / night Observation
                legendKey: (proposalModel.night_obs.toLowerCase() == "yes") ? 'night' : 'day',
                legendLabel: (proposalModel.night_obs.toLowerCase() == "yes") ? 'Night Observation' : 'Anytime Observation',
                labelColor: backgroundColor,
                //Avoid Sunset/Sunrise
                avoidColor: "#ff0000",
                avoidSunrise: proposalModel.avoid_sunrise_sunset.toLocaleLowerCase() == "yes",
                borderWidth: (proposalModel.avoid_sunrise_sunset.toLowerCase() === "yes") ? 2.5 : 1,
                preferredDates: proposalModel.preferred_dates_start_date.length > 0,
              },
            });
        }
        });

        const map = new Map<string, any>();
        events.forEach(event => {
          const props = event.extendedProps;
          // Day / night Observation
          if (props?.legendKey && !map.has(props.legendKey)) {
            map.set(props.legendKey, {
              key: props.legendKey,
              label: props.legendLabel,
              color: props.labelColor
            });
          }
          // Build block
          if (props?.isBuildBlock && !map.has('build')) {
            map.set('build', {
              key: 'build',
              label: 'Build Block',
              color: props.buildColor
            });
          }
          // Avoid Sunrise/ Sunset
          if (props?.avoidSunrise && !map.has('avoid')) {
            map.set('avoid', {
              key: 'avoid',
              label: 'Avoid Sunrise/Sunset',
              color: props.avoidColor
            });
          }
          // Preferred Dates
          if (props?.preferredDates && !map.has('preferredDates')) {
            map.set('preferredDates', {
              key: 'preferredDates',
              label: 'Has preferred dates',
              icon: '⭐',
              color: null,
              borderWidth: 0,
              backgroundImage: null
            });
          } 
        });
        this.calendarLegend = Array.from(map.values());

        this.timetable = {
          id: Number(timetableModel.id),
          name: timetableModel.name,
          start_date: new Date(timetableModel.start_date),
          end_date: new Date(timetableModel.end_date),
          flight_block: timetableModel.flight_block,
          proposals: proposals
        };
        eventsSignal.set(events);
        proposalsSignal.set(proposals);
        this.isLoading = false;
      },
      error: (error: Error) => {
        console.log(error);
      }
    });
  }
}
