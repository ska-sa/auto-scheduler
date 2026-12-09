import { Component, signal, Input, Output, EventEmitter, SimpleChanges, ChangeDetectionStrategy, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FullCalendarComponent, FullCalendarModule } from '@fullcalendar/angular';
import { CalendarOptions, DateSelectArg, EventClickArg, EventApi, EventContentArg } from '@fullcalendar/core';
import interactionPlugin from '@fullcalendar/interaction';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import listPlugin from '@fullcalendar/list';
import { Proposal } from '../../interfaces/proposal';
import { BUILD_SECONDS, PHASE_UP_SECONDS, UnscheduledReason, UnscheduledReasons } from '../../interfaces/unscheduled-reason';

const CALENDAR_SLOT_MINUTES = 30; // FullCalendar's default slotDuration
const SCHEDULER_SLOT_MINUTES = 5;

@Component({
  selector: 'app-calendar',
  imports: [
    CommonModule,
    FullCalendarModule
  ],
  templateUrl: './calendar.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  host: {
    '[class.selection-mode]': 'selectionMode',
    '[class.showing-reasons]': '!!unscheduledReasons',
    '(mousemove)': 'handleMouseMove($event)',
    '(mouseleave)': 'clearHover()',
  },
  styleUrls: ['./calendar.component.css']
})
export class CalendarComponent {
  calendarVisible = signal(true);
  currentViewType = 'timeGridWeek';
  @Input() legend: { key: string; label: string; color?: string; borderWidth: number; backgroundImage?: string; icon?: string;}[] = [];
  @Input() calendarEvents: any[] = [];
  @Input() selectionMode = false;
  @Input() selectedIds: ReadonlySet<number> = new Set();
  @Input() failedExports: ReadonlyMap<number, string> = new Map();
  @Input() unscheduledReasons: UnscheduledReasons | null = null;
  hover: { start: Date; message?: string; x: number; y: number } | null = null;
  @Output() observationClicked = new EventEmitter<number>();
  @Output() observationToggled = new EventEmitter<number>();
  @Output() rangeSelected = new EventEmitter<number[]>();
  @ViewChild(FullCalendarComponent) fullCalendar?: FullCalendarComponent;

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
    editable: false,
    selectable: false,
    selectMirror: true,
    select: this.handleRangeSelect.bind(this),
    eventClassNames: this.getEventClassNames.bind(this),
    dayMaxEvents: true,
    height: 'auto', // prevents vertical scroll
    contentHeight: 'auto',
    expandRows: true, // for timeGrid
    handleWindowResize: true,
    windowResizeDelay: 100, // optional
    eventClick: this.handleEventClick.bind(this),
    eventsSet: this.handleEvents.bind(this),
    eventDidMount: (info) => {
      if (info.el.classList.contains('fc-bg-event')) {
        return;
      }
      const borderWidth = info.event.extendedProps['borderWidth'] || 1;
      info.el.style.borderWidth = borderWidth + 'px';
      info.el.style.borderStyle = 'solid';
      info.el.style.borderColor = info.event.borderColor;
      if (info.event.extendedProps['observationId'] != null) {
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

    if (changes['selectionMode'] || changes['selectedIds'] || changes['failedExports']) {
      this.calendarOptions.update(options => ({
        ...options,
        selectable: this.selectionMode,
        // A new function reference makes FullCalendar re-render events with the updated classes.
        eventClassNames: this.getEventClassNames.bind(this),
      }));
    }

    if (changes['unscheduledReasons']) {
      this.showStartWindows();
    }
  }

  showStartWindows() {
    this.clearHover();
    const startWindows = this.unscheduledReasons?.startWindows ?? [];
    // Merged into `events`: changing the `eventSources` option makes FullCalendar drop the `events` source
    this.calendarOptions.update(options => ({
      ...options,
      events: [
        ...this.calendarEvents,
        ...startWindows.map(window => ({ start: window.start, end: window.end, display: 'background', classNames: ['start-window'] })),
      ],
    }));

    // Jump to the first start window if none are in view
    const view = this.fullCalendar?.getApi().view;
    if (view && startWindows.length > 0 && !startWindows.some(window => window.start < view.activeEnd && window.end > view.activeStart)) {
      this.goToDate(startWindows[0].start);
    }
  }

  // Shows why the selected observation couldn't start at the hovered time, with a ghost of it starting there
  handleMouseMove(event: MouseEvent) {
    const api = this.fullCalendar?.getApi();
    if (!api || !this.unscheduledReasons) {
      return;
    }

    const elements = document.elementsFromPoint(event.clientX, event.clientY) as HTMLElement[];
    const column = elements.find(element => element.matches('.fc-timegrid-col[data-date]'));
    const slot = elements.find(element => element.matches('.fc-timegrid-slot-lane[data-time]'));
    if (!column || !slot) {
      this.clearHover();
      return;
    }

    const rect = slot.getBoundingClientRect();
    const minutesIntoSlot = Math.floor((event.clientY - rect.top) / rect.height * CALENDAR_SLOT_MINUTES / SCHEDULER_SLOT_MINUTES) * SCHEDULER_SLOT_MINUTES;
    const start = new Date(new Date(`${column.dataset['date']}T${slot.dataset['time']}Z`).getTime() + minutesIntoSlot * 60 * 1000);

    if (this.hover?.start.getTime() === start.getTime()) {
      this.hover = { ...this.hover, x: event.clientX, y: event.clientY };
      return;
    }

    const range = this.unscheduledReasons.ranges.find(range => range.start <= start && start < range.end);
    this.hover = { start, message: range?.message, x: event.clientX, y: event.clientY };

    const observation = this.unscheduledReasons.observation;
    const ghosts: any[] = [{
      start,
      end: new Date(start.getTime() + observation.simulated_duration * 1000),
      title: observation.proposal_id,
      color: observation.night_obs ? '#0000a3' : '#ffa400',
    }];

    // Preparation order: build -> phase-up -> observation, only drawn when it's why the observation couldn't start
    const phaseUpSeconds = range?.reason === UnscheduledReason.NO_TIME_FOR_PHASE_UP || range?.reason === UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP ? PHASE_UP_SECONDS : 0;
    const buildSeconds = range?.reason === UnscheduledReason.NO_TIME_FOR_BUILD || range?.reason === UnscheduledReason.NO_TIME_FOR_BUILD_AND_PHASE_UP ? BUILD_SECONDS : 0;
    const phaseUpStart = new Date(start.getTime() - phaseUpSeconds * 1000);
    if (phaseUpSeconds > 0) {
      ghosts.push({ start: phaseUpStart, end: start, color: '#198754' });
    }
    if (buildSeconds > 0) {
      ghosts.push({ start: new Date(phaseUpStart.getTime() - buildSeconds * 1000), end: phaseUpStart, color: '#808080' });
    }

    api.getEventSourceById('ghost')?.remove();
    api.addEventSource({ id: 'ghost', display: 'background', classNames: ['ghost'], events: ghosts });
  }

  clearHover() {
    this.hover = null;
    this.fullCalendar?.getApi().getEventSourceById('ghost')?.remove();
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

  handleEvents(events: EventApi[]) {
    this.currentEvents.set(events);
  }

  handleEventClick(clickInfo: EventClickArg) {
    const observationId = clickInfo.event.extendedProps['observationId'];
    if (observationId == null) {
      return;
    }

    if (this.selectionMode) {
      this.observationToggled.emit(observationId);
    } else {
      this.observationClicked.emit(observationId);
    }
  }

  handleRangeSelect(selectInfo: DateSelectArg) {
    const calendarApi = selectInfo.view.calendar;
    calendarApi.unselect();

    const observationIds = calendarApi.getEvents()
      .filter(event => event.extendedProps['observationId'] != null && event.start
        && event.start >= selectInfo.start && event.start < selectInfo.end)
      .map(event => event.extendedProps['observationId'] as number);

    if (observationIds.length > 0) {
      this.rangeSelected.emit(observationIds);
    }
  }

  getEventClassNames(arg: EventContentArg): string[] {
    if (!this.selectionMode) {
      return [];
    }
    const observationId = arg.event.extendedProps['observationId'];
    if (observationId == null) {
      return ['obs-unselectable'];
    }
    if (this.failedExports.has(observationId)) {
      return ['obs-selectable', 'obs-export-failed'];
    }
    return this.selectedIds.has(observationId) ? ['obs-selectable', 'obs-selected'] : ['obs-selectable'];
  }

  goToDate(date: Date) {
    this.fullCalendar?.getApi().gotoDate(date);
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
