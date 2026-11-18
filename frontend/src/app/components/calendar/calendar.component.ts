import { Component, signal, Input, Output, EventEmitter, SimpleChanges, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FullCalendarModule } from '@fullcalendar/angular';
import { CalendarOptions, DateSelectArg, EventClickArg, EventApi } from '@fullcalendar/core';
import interactionPlugin from '@fullcalendar/interaction';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import listPlugin from '@fullcalendar/list';
import { Proposal } from '../../interfaces/proposal';

@Component({
  selector: 'app-calendar',
  imports: [
    CommonModule,
    FullCalendarModule
  ],
  templateUrl: './calendar.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./calendar.component.css']
})
export class CalendarComponent {
  calendarVisible = signal(true);
  currentViewType = 'timeGridWeek';
  @Input() legend: { key: string; label: string; color?: string; borderWidth: number; backgroundImage?: string; icon?: string;}[] = [];
  @Input() calendarEvents: any[] = [];
  @Output() observationClicked = new EventEmitter<number>();

  calendarOptions = signal<CalendarOptions>({
    plugins: [
      interactionPlugin,
      dayGridPlugin,
      timeGridPlugin,
      listPlugin,
    ],
    headerToolbar: {
      left: 'prev,next today',
      center: 'title',
      right: 'dayGridMonth,timeGridWeek,timeGridDay,listWeek'
    },
    viewDidMount: (arg) => {
      this.currentViewType = arg.view.type;
    },
    initialView: 'timeGridWeek',
    timeZone: 'UTC',
    initialEvents: [],
    events: this.calendarEvents,
    weekends: true,
    editable: true,
    selectable: true,
    selectMirror: true,
    dayMaxEvents: true,
    height: 'auto', // prevents vertical scroll
    contentHeight: 'auto',
    expandRows: true, // for timeGrid
    handleWindowResize: true,
    windowResizeDelay: 100, // optional
    select: this.handleDateSelect.bind(this),
    eventClick: this.handleEventClick.bind(this),
    eventsSet: this.handleEvents.bind(this),
    eventDidMount: (info) => {
      const borderWidth = info.event.extendedProps['borderWidth'] || 1;
      info.el.style.borderWidth = borderWidth + 'px';
      info.el.style.borderStyle = 'solid';
      info.el.style.borderColor = info.event.borderColor;
      if (info.event.extendedProps['observationId']) {
        info.el.style.cursor = 'pointer';
      }
    }
  });
  currentEvents = signal<EventApi[]>(this.calendarEvents);

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['calendarEvents'] && this.calendarEvents.length > 0) {
      this.calendarOptions.update(options => ({
        ...options,
        events: this.calendarEvents,
      }));
    }
  }

  handleCalendarToggle() {
    this.calendarVisible.update((bool) => !bool);
  }

  handleWeekendsToggle() {
    this.calendarOptions.update((options) => ({
      ...options,
      weekends: !options.weekends,
    }));
  }

  handleDateSelect(selectInfo: DateSelectArg) {
    const title = prompt('Please enter a new title for your event');
    const calendarApi = selectInfo.view.calendar;

    calendarApi.unselect(); // clear date selection

    if (title) {
      calendarApi.addEvent({
        id: this.calendarEvents.length.toString(),
        title,
        start: selectInfo.startStr,
        end: selectInfo.endStr,
        allDay: selectInfo.allDay
      });
    }
  }

  handleEvents(events: EventApi[]) {
    this.currentEvents.set(events);
  }

  handleEventClick(clickInfo: EventClickArg) {
    const observationId = clickInfo.event.extendedProps['observationId'];
    if (observationId) {
      this.observationClicked.emit(observationId);
    }
  }

  isListView(): boolean {
    return this.currentViewType.startsWith('list');
  }

  getTooltipContent(arg: any): string {
  const title = arg.event.title;
  const time = arg.timeText;
  const details = arg.event.extendedProps.details || [];

  return [title, ...details].join('\n');
  }

  objectKeys(obj: any): string[] {
  return Object.keys(obj);
}

  getKeyValue(key: string, proposal: Proposal) : string{
    return `${proposal[key as keyof Proposal]}`;
  }
}
