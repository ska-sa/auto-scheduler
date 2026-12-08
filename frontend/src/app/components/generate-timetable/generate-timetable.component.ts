import { Component, ElementRef, OnDestroy, OnInit, TemplateRef, ViewChild, ChangeDetectionStrategy } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { AbstractControl, FormArray, FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, ValidationErrors, ValidatorFn, Validators } from '@angular/forms';
import { TimetableService } from '../../services/timetable.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { Proposal } from '../../interfaces/proposal';
import { finalize, Subscription } from 'rxjs';
import { CommonModule } from '@angular/common';
import { NgbDropdownModule, NgbModal, NgbModalRef } from '@ng-bootstrap/ng-bootstrap';
import { getProposalSchedulability, proposalToProposalModel, unavailableTimeToUnavailableTimeModel, parseProposalCsv, proposalModelToProposal} from '../../utils';
import { UnavailableTime } from '../../interfaces/unavailable-time';
import { AuthService } from '../../services/auth.service';
import { customRepeatLabel, generateRepeatedUnavailableTimes, UnavailableTimeGenerator } from '../../interfaces/unavailable-time-generator';
import { environment } from '../../../environments/environment';
import { ResourceAvailability } from '../../interfaces/resource-availability-model';
const DEFAULT_SCHEDULING_METHOD = 'reinforcement_learning';

interface CustomRepeatDraft {
  index: number;
  n: number;
  unit: 'every_n_days' | 'every_n_weeks' | 'every_n_months';
}

@Component({
  selector: 'app-generate-timetable',
  templateUrl: './generate-timetable.component.html',
  styleUrls: ['./generate-timetable.component.css'],
  changeDetection: ChangeDetectionStrategy.Eager,
  imports: [
    RouterOutlet,
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    NgbDropdownModule,
  ]
})
export class GenerateTimetableComponent implements OnInit, OnDestroy {
  @ViewChild('fileInput') fileInput!: ElementRef<HTMLInputElement>;
  @ViewChild('formErrors') formErrors?: ElementRef<HTMLDivElement>;

  // proposals loaded from CSV
  proposals: Proposal[] = [];
  // checkbox state per proposal (true = selected)
  proposalsSelection: boolean[] = [];
  remainingHours: number = 0.0;

  unavailableTimePresets: Record<string, UnavailableTimeGenerator> = {
    "SARAO Wendesday Flight to Site": { label: 'SARAO Flight', start_datetime: new Date('2026-06-24T06:00:00Z'), duration_minutes: 60, repeat: { type: 'every_n_weeks', n: 1 } },
    "SARAO Wendesday Return Flight": { label: 'SARAO Flight', start_datetime: new Date('2026-06-24T13:00:00Z'), duration_minutes: 120, repeat: { type: 'every_n_weeks', n: 1 } },
    "SARAO Wendesday Maintenance": { label: 'SARAO Maintenance', start_datetime: new Date('2026-06-24T07:00:00Z'), duration_minutes: 360, repeat: { type: 'every_n_weeks', n: 1 } },
    "SKAO Monday Flight to Site": { label: 'SKAO Flight', start_datetime: new Date('2026-06-22T06:00:00Z'), duration_minutes: 60, repeat: { type: 'every_n_weeks', n: 2 } },
    "SKAO Monday Return Flight": { label: 'SKAO Flight', start_datetime: new Date('2026-06-22T14:00:00Z'), duration_minutes: 60, repeat: { type: 'every_n_weeks', n: 2 } },
    "SKAO Friday Flight to Site": { label: 'SKAO Flight', start_datetime: new Date('2026-06-26T06:00:00Z'), duration_minutes: 60, repeat: { type: 'every_n_weeks', n: 2 } },
    "SKAO Friday Return Flight": { label: 'SKAO Flight', start_datetime: new Date('2026-06-26T13:00:00Z'), duration_minutes: 60, repeat: { type: 'every_n_weeks', n: 2 } },
  };

  unavailableTimeGenerators: UnavailableTimeGenerator[] =
    Object.values(this.unavailableTimePresets).map(p => this.cloneUnavailableTimePreset(p));
  
  // resource availability 
  resourceDefaults: ResourceAvailability = {
    instrument_pool_resources: [],
    minimum_antennas: 58,
    instrument_band: 'l'
  }

  useRunOverrides = false;
  isLoadingDefaults = false;
  isSavingDefaults = false;
  isResourceExpanded = false;
  resourceDefaultsSaved = false

  instrumentResources = [
    'APSUSE_1',
    'APSUSE_2',
    'APSUSE_3',
    'APSUSE_4',
    'BLUSE_1',
    'BLUSE_2',
    'BLUSE_3',
    'BLUSE_4',
    'CBF_1',
    'CBF_2',
    'CBF_3',
    'CBF_4',
    'CBF_DEV_1',
    'CBF_DEV_2',
    'CBF_DEV_3',
    'CBF_DEV_4',
    'CBF_PLUS_DEV_1',
    'CBF_PLUS_DEV_2',
    'CBF_PLUS_DEV_3',
    'CBF_PLUS_DEV_4',
    'FBFUSE_1',
    'FBFUSE_2',
    'FBFUSE_3',
    'FBFUSE_4',
    'TUSE_1',
    'TUSE_2',
    'TUSE_3',
    'TUSE_4',
    'PTUSE_1',
    'PTUSE_2',
    'PTUSE_3',
    'PTUSE_4',
    'SDP_1',
    'SDP_2',
    'SDP_3',
    'SDP_4',
    'X089',
    'E017',
    'E018',
    'E107',
    'E110',
    'E115',
    'E116',
    'E117',
    'E118',
    'E119',
    'E121'
  ];
  instrumentBands = [
    'l',
    's',
    'u'
  ];

  // reactive form
  generateTimetableForm: FormGroup;
  observationApiForm: FormGroup;
  resourceForm: FormGroup;


  // UI state
  isLoading = false;
  isReadingCsv = false;
  showProposalsList = false;
  showModelSelection = false;
  csvError: string | null = null;
  submissionError: string | null = null;
  showObservationApi = false;
  isLoadingObservations = false;
  observationApiError = '';
  observationsLoaded = false;
  observationStates = ['SUBMITTED', 'QUEUED', 'COMPLETED', 'ACCEPTED'];

  formChangesSub?: Subscription;
  createdBy = '';
  
  // Step
  step: number = 1;

  constructor(
    private fb: FormBuilder,
    private timetableService: TimetableService,
    private authService: AuthService,
    private router: Router,
    private modalService: NgbModal,
  ) {


    this.observationApiForm = this.fb.nonNullable.group(
      {
        obsStartDate: ['', Validators.required],
        obsEndDate: ['', [Validators.required, this.noFutureDate]],
        states: this.fb.nonNullable.control<string[]>([...this.observationStates], {
          validators: [Validators.required],
        }),
        size: this.fb.control<number | null>(null, [
          Validators.min(1),
          Validators.pattern(/^\d+$/),
        ]),     
      },
      {
        validators: control => {
          const start = control.get('obsStartDate')?.value;
          const end = control.get('obsEndDate')?.value;

          return start && end && end < start
            ? { dateRange: true }
            : null;
        },
      }
    );

    this.generateTimetableForm = this.fb.group({
      startDate: ['', [Validators.required, this.dateValidator()]],
      endDate: ['', [Validators.required, this.dateValidator()]],
      proposalCsv: [null, [Validators.required]],
      flightOn: [false],
      // keep a formarray for proposals for validity
      proposals: this.fb.array([]),
      isPublic: [false],
    }, {
      validators: [this.dateRangeValidator]
    });

    this.resourceForm = this.fb.nonNullable.group({
      instrument_pool_resources: [
        [] as string[], Validators.required
      ],
      minimum_antennas: [
        {
          value: 58
          // disabled: !this.useRunOverrides
        }, 
        [
          Validators.required, 
          Validators.min(1), 
          Validators.max(64)
        ]
      ],
      instrument_band: [
        'l',
        Validators.required
      ]

    });

    // Add scheduling method control separately (not nested) so it's visible in step 3
    this.generateTimetableForm.addControl('schedulingMethod', this.fb.control(DEFAULT_SCHEDULING_METHOD, Validators.required));
  }

  ngOnInit(): void {
    this.authService.getCurrentUser().subscribe(user => {
      const fullName = [user.first_name, user.last_name]
        .filter(Boolean)
        .join(' ');

      this.createdBy = user.name
        || fullName
        || user.username
        || user.email
        || 'Unknown user';
    });
    this.loadResourceDefaults();

    // Recompute remainingHours whenever startDate/endDate changes
    this.formChangesSub = this.generateTimetableForm.valueChanges.subscribe(() => {
      this.recomputeRemainingHours();
    });

  }

  ngOnDestroy(): void {
    this.formChangesSub?.unsubscribe();
  }

  /* -------------------------
     Validators
  ------------------------- */
  dateValidator(): ValidatorFn {
    return (control: AbstractControl) => {
      const v = control.value;
      if (!v) return null;
      // HTML date input gives yyyy-mm-dd — basic check
      const parts = String(v).split('-').map(Number);
      if (parts.length !== 3) return { invalidDate: true };
      const [y, m, d] = parts;
      const dt = new Date(y, m - 1, d);
      if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return { invalidDate: true };
      return null;
    };
  }

  dateRangeValidator(group: FormGroup): { [k: string]: boolean } | null {
    const s = group.get('startDate')?.value;
    const e = group.get('endDate')?.value;
    if (!s || !e) return null;
    const sd = new Date(s); sd.setHours(0, 0, 0, 0);
    const ed = new Date(e); ed.setHours(0, 0, 0, 0);
    return ed < sd ? { dateRangeInvalid: true } : null;
  }

  private focusFormErrors(): void {
    setTimeout(() => {
      this.formErrors?.nativeElement.focus({ preventScroll: true });
      this.formErrors?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  private noFutureDate(control: AbstractControl): ValidationErrors | null {
    if (!control.value) return null;

    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const today = `${year}-${month}-${day}`;

    return control.value > today ? { futureDate: true } : null;
  }

  /* -------------------------
     Helpers for proposals FormArray
  ------------------------- */
  get proposalsArray(): FormArray {
    return this.generateTimetableForm.get('proposals') as FormArray;
  }

  rebuildProposalsFormArray(): void {
    const ctrls = this.proposals.map((_, i) => this.fb.control(this.proposalsSelection[i] ?? false));
    this.generateTimetableForm.setControl('proposals', this.fb.array(ctrls));
  }

  selectObservationApi(): void {
    this.showObservationApi = true;
    this.showCsvUpload = false;
    this.showUploadOptions = false;
    this.observationApiError = '';

    const csvControl = this.generateTimetableForm.get('proposalCsv');
    csvControl?.removeValidators(Validators.required);
    csvControl?.updateValueAndValidity();
  }

  selectCsvUpload(): void {
    this.showObservationApi = false;
    this.showCsvUpload = true;
    this.showUploadOptions = false;
    this.observationApiError = '';

    const csvControl = this.generateTimetableForm.get('proposalCsv');
    csvControl?.addValidators(Validators.required);
    csvControl?.updateValueAndValidity();
  }

  /* -------------------------
     File handling (CSV)
  ------------------------- */

  async handleCsvUpload(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    this.csvError = null;
    this.proposals = [];
    this.proposalsSelection = [];
    this.rebuildProposalsFormArray();
    this.generateTimetableForm.patchValue({ proposalCsv: null });
    this.generateTimetableForm.get('proposalCsv')?.markAsTouched();

    try {
      if (!file) throw new Error('Please upload an observations CSV file.');
      if (!file.name.toLowerCase().endsWith('.csv')) throw new Error('Please choose a .csv file.');
      this.isReadingCsv = true;
      this.proposals = await parseProposalCsv(file);
      
      this.proposalsSelection =
        new Array(this.proposals.length).fill(true);

      this.rebuildProposalsFormArray();
      this.generateTimetableForm.patchValue({ proposalCsv: file });
      this.showProposalsList = true;
      this.recomputeRemainingHours();
    } catch (error) {
      this.csvError =
        error instanceof Error
          ? error.message
          : 'Failed to process CSV file.';

      this.clearFileInput();
      this.focusFormErrors();
    } finally {
      this.isReadingCsv = false;
    }
  }

  isSchedulable(index: number) {
    return getProposalSchedulability(
      this.proposals[index],
      this.generateTimetableForm.get('startDate')?.value,
      this.generateTimetableForm.get('endDate')?.value,
    );
  }

  showUploadOptions = false;
  showCsvUpload = false;

  /* -------------------------
    OPT API Handling
  ------------------------- */
  observationApi(): void {
    if (
      this.observationApiForm.invalid ||
      this.isLoadingObservations ||
      this.isLoading ||
      this.isReadingCsv
    ) {
      this.observationApiForm.markAllAsTouched();
      return;
    }

    const { obsStartDate, obsEndDate, states, size } =
      this.observationApiForm.getRawValue();

    const requestedSize = size || null;

    this.isLoadingObservations = true;
    this.observationApiError = '';

    this.timetableService
      .getObservationsAPI(obsStartDate, obsEndDate, states, requestedSize)
      .pipe(
        finalize(() => {
          this.isLoadingObservations = false;
        }),
      )
      .subscribe({
        next: observations => {
          this.proposals = observations.map(proposalModelToProposal);
          this.proposalsSelection =
            new Array(this.proposals.length).fill(true);

          this.rebuildProposalsFormArray();
          this.showProposalsList = true;
          this.recomputeRemainingHours();
          console.log('Observations received:', observations);
          this.observationsLoaded = true;
          this.isLoadingObservations = false;
        },
        error: error => {
          const detail = error.error?.detail;

          this.observationApiError =
            typeof detail === 'string'
              ? detail
              : 'Could not load observations.';
        },
      });
  }

  isHighlighted(index: number): boolean {
    return !this.isSchedulable(index).schedulable;
  }

  hoverReason(index: number): string | null {
    const result = this.isSchedulable(index);
    return result.schedulable
      ? null
      : JSON.stringify(result.reasons, null, 2);
  }
  
  private clearFileInput(): void {
    // clear file input and form control
    if (this.fileInput?.nativeElement) this.fileInput.nativeElement.value = '';
    this.generateTimetableForm.patchValue({ proposalCsv: null });
  }
  /* -------------------------
    Resource Availability
  ------------------------- */
  loadResourceDefaults(): void {
    this.isLoadingDefaults = true;

    this.timetableService.getResourcesDefaults().subscribe({
      next: (defaults) => {
        this.resourceDefaults = defaults;
        this.resourceForm.patchValue(defaults);
        this.useRunOverrides = false;
        this.isLoadingDefaults = false;
      },
      error: (error) => {
        console.error('Failed to load resource defaults', error);
        this.isLoadingDefaults = false;
      }
    });
  }

  toggleResourceOverrides(enabled: boolean): void {
    this.useRunOverrides = enabled;

    const controls = [
      'minimumAntennas',
      'instrumentPoolResources',
      'instrumentBand'
    ];

    controls.forEach(controlName => {
      const control = this.generateTimetableForm.get(controlName);

      if (enabled) {
        control?.enable();
      } else {
        control?.disable();
      }
    });
  }

  saveResourceDefaults(): void {
    if (this.resourceForm.invalid) {
      this.resourceForm.markAllAsTouched();
      return;
    }

    this.isSavingDefaults = true;
    this.resourceDefaultsSaved = false;

    const configuration = this.resourceForm.getRawValue() as ResourceAvailability;

  this.timetableService.saveResourcesDefaults(configuration).subscribe({
    next: (savedDefaults) => {
      this.resourceDefaults = savedDefaults;
      this.resourceForm.patchValue(savedDefaults);
      this.useRunOverrides = false;
      this.resourceDefaultsSaved = true;
      this.isSavingDefaults = false;
    },
    error: (error) => {
      console.error('Failed to save resource defaults', error);
      this.isSavingDefaults = false;
      this.resourceDefaultsSaved = false;
    }
  });
  }

  onCheckboxChange(
    controlName: string,
    value: string,
    event: Event
  ): void {
    const checked = (event.target as HTMLInputElement).checked;

    const control = this.resourceForm.get(controlName);

    if (!control) {
      return;
    }

    const selectedValues: string[] = control.value ?? [];

    if (checked) {
      control.setValue(
        selectedValues.includes(value)
          ? selectedValues
          : [...selectedValues, value]
      );
    } else {
      control.setValue(
        selectedValues.filter(item => item !== value)
      );
    }

    control.markAsDirty();
    control.markAsTouched();
  }
  

  /* -------------------------
     Selection helpers
  ------------------------- */

  /** Toggle selection by index */
  toggleProposalSelection(index: number): void {
    if (this.isLoading) return;
    // If proposals list not ready, ignore
    if (!this.proposals || !this.proposals[index]) return;

    // flip boolean
    this.proposalsSelection[index] = !this.proposalsSelection[index];

    // keep FormArray consistent
    if (this.proposalsArray && this.proposalsArray.at(index)) {
      this.proposalsArray.at(index).setValue(this.proposalsSelection[index]);
    }

    // recompute remaining capacity
    this.recomputeRemainingHours();
  }

  toggleObservationState(state: string, checked: boolean): void {
    const control = this.observationApiForm.controls['states'];
    control.setValue(
      checked
        ? [...control.value, state]
        : control.value.filter((value: string) => value !== state)
    );
    control.markAsDirty();
    control.markAsTouched();
}
  /** Auto select sequential proposals until the next selection would make remaining negative */
  autoSelectUntilLimit(): void {
    if (!this.generateTimetableForm.get('startDate')?.value || !this.generateTimetableForm.get('endDate')?.value) {
      // cannot compute without dates
      return;
    }

    // reset selections
    this.proposalsSelection.fill(false);
    this.rebuildProposalsFormArray();

    for (let i = 0; i < this.proposals.length; i++) {
      // if selecting this proposal keeps remaining non-negative, select it
      const currentSelectedSeconds = this.totalSelectedSeconds();
      const candidate = this.proposals[i].simulated_duration;
      const totalSecIfSelected = currentSelectedSeconds + candidate;
      const hoursIfSelected = totalSecIfSelected / 3600.0;

      const maxHours = this.timetableTotalHours();
      if (hoursIfSelected <= maxHours) {
        this.proposalsSelection[i] = true;
        if (this.proposalsArray.at(i)) this.proposalsArray.at(i).setValue(true);
      } else {
        // selecting this one would overflow — stop auto-selection
        //break;
      }
    }

    this.recomputeRemainingHours();
  }

  /** total seconds of currently selected proposals */
  totalSelectedSeconds(): number {
    return this.proposals.reduce((acc, p, i) => acc + (!this.isHighlighted(i) && this.proposalsSelection[i] ? p.simulated_duration : 0), 0);
  }

  /** total timetable hours between start and end (inclusive days) */
  timetableTotalHours(): number {
    const s = this.generateTimetableForm.get('startDate')?.value;
    const e = this.generateTimetableForm.get('endDate')?.value;
    if (!s || !e) return 0;
    const sd = new Date(s); sd.setHours(0, 0, 0, 0);
    const ed = new Date(e); ed.setHours(0, 0, 0, 0);
    const days = Math.floor((ed.getTime() - sd.getTime()) / (24 * 3600 * 1000)) + 1;
    return Math.max(0, days * 24);
  }

  /** recompute remainingHours (hours left) and clamp to >= 0 */
  recomputeRemainingHours(): void {
    const maxHours = this.timetableTotalHours();
    const selectedHours = this.totalSelectedSeconds() / 3600.0;
    let rem = maxHours - selectedHours;
    if (!Number.isFinite(rem)) rem = 0;
    // keep non-negative for UX (if negative, still show negative but generation disabled)
    this.remainingHours = Math.max(-9999, rem);
  }

  /* -------------------------
     Navigation / buttons
  ------------------------- */

  // Next from step 1 -> show proposals (keeps step1 visible but disables controls)
  step1Next(): void {
    // validate dates and csv presence first
    if (this.generateTimetableForm.invalid) {
      this.generateTimetableForm.markAllAsTouched();
      this.focusFormErrors();
      return;
    }
    this.step = 2;
    this.showProposalsList = true;
    // auto-select based on current state
    // this.autoSelectUntilLimit();
    // focus proposals step (small UX hint via scroll)
    setTimeout(() => {
      const el = document.getElementById('proposals-step');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 50);
  }

  // Back: go one step back in UI (if in model selection -> proposals; if proposals -> step1)
  back(): void {
    this.step -= 1;
    if (this.showModelSelection) {
      this.showModelSelection = false;
      // keep proposals visible
      setTimeout(() => document.getElementById('proposals-step')?.scrollIntoView({ behavior: 'smooth' }), 50);
      return;
    }
    if (this.showProposalsList) {
      // hide proposals view but keep step 1 visible
      this.showProposalsList = false;
      setTimeout(() => document.getElementById('dates-step')?.scrollIntoView({ behavior: 'smooth' }), 50);
      return;
    }
    // otherwise reset fully (Cancel)
    this.cancelTimetableGeneration();
  }

  step2Next(): void {
    this.generateTimetableForm.markAllAsTouched();
    if (this.generateTimetableForm.invalid) {
      this.focusFormErrors();
      return;
    }
    this.step = 3;
  }

  removeUnavailableTimeGenerator(index: number): void {
    if (index < 0 || index >= this.unavailableTimeGenerators.length) return;
    this.unavailableTimeGenerators.splice(index, 1);
  }

  get presetNames(): string[] {
    return Object.keys(this.unavailableTimePresets);
  }

  private cloneUnavailableTimePreset(preset: UnavailableTimeGenerator): UnavailableTimeGenerator {
    return {
      ...preset,
      start_datetime: new Date(preset.start_datetime),
      repeat: { ...preset.repeat },
    };
  }

  addUnavailableTime(): void {
    this.unavailableTimeGenerators.push({
      label: 'New Unavailable Time',
      start_datetime: new Date(),
      duration_minutes: 60,
      repeat: { type: 'none', n: 0 }
    });
  }

  addUnavailableTimeFromPreset(name: string): void {
    const preset = this.unavailableTimePresets[name];
    if (!preset) return;
    this.unavailableTimeGenerators.push(this.cloneUnavailableTimePreset(preset));
  }

  toLocalDatetimeInputValue(date: Date): string {
    const pad = (n: number) => n.toString().padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
  }

  compareRepeat(a: UnavailableTimeGenerator['repeat'], b: UnavailableTimeGenerator['repeat']): boolean {
    return a?.type === b?.type && (a?.n === b?.n || a?.type === 'none');
  }

  readonly standardRepeats: UnavailableTimeGenerator['repeat'][] = [
    { type: 'none', n: 0 }, { type: 'every_n_days', n: 1 }, { type: 'every_n_weeks', n: 1 }, { type: 'every_n_months', n: 1 }
  ];

  readonly customOption = { type: 'custom', n: 0 } as unknown as UnavailableTimeGenerator['repeat'];

  isCustomRepeat(repeat: UnavailableTimeGenerator['repeat']): boolean {
    return !this.standardRepeats.some(r => this.compareRepeat(r, repeat));
  }

  customRepeatLabel = customRepeatLabel;

  customRepeatDraft: CustomRepeatDraft | null = null;
  private customRepeatModalRef?: NgbModalRef;

  onRepeatSelectChange(index: number, value: UnavailableTimeGenerator['repeat'], modalTpl: TemplateRef<any>): void {
    if (value === this.customOption) {
      const generator = this.unavailableTimeGenerators[index];
      generator.repeat = { ...generator.repeat };
      this.openCustomRepeatModal(index, modalTpl);
      return;
    }
    this.unavailableTimeGenerators[index].repeat = value;
  }

  openCustomRepeatModal(index: number, modalTpl: TemplateRef<any>): void {
    const current = this.unavailableTimeGenerators[index].repeat;
    this.customRepeatDraft = {
      index,
      n: current.type === 'none' ? 1 : Math.max(1, current.n),
      unit: current.type === 'none' ? 'every_n_weeks' : current.type,
    };
    this.customRepeatModalRef = this.modalService.open(modalTpl, { centered: true });
  }

  saveCustomRepeat(): void {
    if (!this.customRepeatDraft) return;
    const { index, n, unit } = this.customRepeatDraft;
    this.unavailableTimeGenerators[index].repeat = { type: unit, n: Math.max(1, n) };
    this.customRepeatModalRef?.close();
    this.customRepeatDraft = null;
  }

  cancelCustomRepeat(): void {
    this.customRepeatModalRef?.dismiss();
    this.customRepeatDraft = null;
  }

  updateUnavailableTimeGeneratorStart(index: number, event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    if (!value) return;
    this.unavailableTimeGenerators[index].start_datetime = new Date(value);
  }

  // Next from proposals -> model selection
  step3Next(): void {
    this.generateTimetableForm.markAllAsTouched();
    if (this.generateTimetableForm.invalid) {
      this.focusFormErrors();
      return;
    }
    this.step = 4;
    // TODO: temporary fix for MLOPS-129
    // if (this.remainingHours < 0) {
    //   alert('Selected proposals exceed timetable duration. Reduce selection.');
    //   return;
    // }
    this.showModelSelection = true;
    setTimeout(() => document.getElementById('model-step')?.scrollIntoView({ behavior: 'smooth' }), 50);
  }

  cancelTimetableGeneration(): void {
    // reset everything
    this.generateTimetableForm.reset();
    // reset scheduling method default
    this.generateTimetableForm.patchValue({ schedulingMethod: DEFAULT_SCHEDULING_METHOD });
    this.proposals = [];
    this.proposalsSelection = [];
    this.showProposalsList = false;
    this.showModelSelection = false;
    this.remainingHours = 0;
    this.csvError = null;
    this.submissionError = null;
    // clear file input
    this.clearFileInput();
  }

  /* -------------------------
     Submit / generate
  ------------------------- */

  async generateTimetable(): Promise<void> {
    if (this.isLoading || this.isReadingCsv) return;
    this.submissionError = null;
    this.generateTimetableForm.markAllAsTouched();
    if (this.generateTimetableForm.invalid) {
      this.focusFormErrors();
      return;
    }
    // TODO: temporary fix for MLOPS-129
    // if (this.remainingHours < 0) {
    //   alert('Selected proposals exceed timetable duration. Please adjust selections.');
    //   return;
    // }

    this.isLoading = true;
    // build selected proposals payload for backend
    const selectedProposals = this.proposals
      .map((p, i) => ({ p, idx: i }))
      .filter(x => this.proposalsSelection[x.idx] && !this.isHighlighted(x.idx))
      .map(x => {
        const p = x.p;
        return proposalToProposalModel(p);
      });
    const startDate = this.generateTimetableForm.get('startDate')?.value;
    const endDate = this.generateTimetableForm.get('endDate')?.value;
    let unavailableTimes: UnavailableTime[] = [];

    // build resource availibility
    if (this.resourceForm.invalid) {
      this.resourceForm.markAllAsTouched();
      return;
    }
    const resourceConfiguration: ResourceAvailability =
      this.useRunOverrides
        ? this.resourceForm.getRawValue() as ResourceAvailability
        : this.resourceDefaults;
    
    // Generate unavailable times from the UI generators
    for (const generator of this.unavailableTimeGenerators) {
      const generatedTimes = generateRepeatedUnavailableTimes(generator, new Date(startDate), new Date(endDate));
      unavailableTimes.push(...generatedTimes);
    }

    const timetableData: TimetableModel = {
      name: '',
      start_date: this.generateTimetableForm.get('startDate')?.value,
      end_date: this.generateTimetableForm.get('endDate')?.value,
      is_public: this.generateTimetableForm.get('isPublic')?.value ? 'Yes' : 'No',
      unavailable_times: unavailableTimes.map(ut => unavailableTimeToUnavailableTimeModel(ut)),
      proposals: selectedProposals,
      scheduling_method: this.generateTimetableForm.get('schedulingMethod')?.value ?? DEFAULT_SCHEDULING_METHOD,
      created_by: this.createdBy,
      csv_filename: this.generateTimetableForm.get('proposalCsv')?.value?.name ?? '',
      status: "pending",
      resource_availability: this.useRunOverrides
        ? this.resourceForm.getRawValue()
        : this.saveResourceDefaults
        };

    // call backend
    this.timetableService.postTimetable(timetableData).subscribe({
      next: () => {
        // reset UI state then navigate
        this.isLoading = false;
        // clear selections
        this.proposalsSelection = new Array(this.proposals.length).fill(false);
        this.generateTimetableForm.reset();
        this.generateTimetableForm.patchValue({ schedulingMethod: DEFAULT_SCHEDULING_METHOD });
        this.clearFileInput();
        this.router.navigate(['user', 'timetables']);
      },
      error: (err) => {
        if (!environment.production) {
          console.error('Generate error:', err);
        }
        this.submissionError = 'Failed to generate timetable. Please try again.';
        this.isLoading = false;
        this.focusFormErrors();
      }
    });
  }
}



