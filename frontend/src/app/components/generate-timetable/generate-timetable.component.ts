import { Component, ElementRef, OnDestroy, OnInit, TemplateRef, ViewChild, ChangeDetectionStrategy } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { AbstractControl, FormArray, FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, ValidatorFn, Validators } from '@angular/forms';
import { TimetableService } from '../../services/timetable.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { Proposal } from '../../interfaces/proposal';
import Papa from 'papaparse';
import { Subscription } from 'rxjs';
import { CommonModule } from '@angular/common';
import { NgbDropdownModule, NgbModal, NgbModalRef } from '@ng-bootstrap/ng-bootstrap';
import { proposalToProposalModel, unavailableTimeToUnavailableTimeModel } from '../../utils';
import { UnavailableTime } from '../../interfaces/unavailable-time';
import { customRepeatLabel, generateRepeatedUnavailableTimes, UnavailableTimeGenerator } from '../../interfaces/unavailable-time-generator';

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

  // reactive form
  generateTimetableForm: FormGroup;

  // UI state
  isLoading = false;
  showProposalsList = false;
  showModelSelection = false;
  csvError: string | null = null;

  formChangesSub?: Subscription;

  private readonly CREATED_BY_STORAGE_KEY = 'createdBy';

  // Step
  step: number = 1;

  // Define schedulability rules as functions that return error messages or null if schedulable
  schedulabilityRules: Record<string, (p: any) => string | null> = {
    ZERO_DURATION: (p: Proposal) =>
      p.simulated_duration <= 0
        ? 'Simulated duration cannot be zero or negative. Value: ' + p.simulated_duration
        : null,

    PREFERRED_OUTSIDE_RANGE: (p: Proposal) => {
      const starts = p.preferred_dates_start_date || [];
      const ends = p.preferred_dates_end_date || [];

      const startDate = this.generateTimetableForm.get('startDate')?.value;
      const endDate = this.generateTimetableForm.get('endDate')?.value;

      if (!startDate || !endDate) return null;

      const sd = new Date(startDate);
      const ed = new Date(endDate);

      let hasOverlap = false;
      const preferredRanges: string[] = [];

      for (let i = 0; i < starts.length; i++) {
        const ps = starts[i];
        const pe = ends[i];
        if (!ps || !pe) continue;

        preferredRanges.push(
          `${ps.toISOString().split('T')[0]} - ${pe.toISOString().split('T')[0]}`
        );

        if (ps <= ed && pe >= sd) {
          hasOverlap = true;
          break;
        }
      }

      return hasOverlap || preferredRanges.length === 0
        ? null
        : `No preferred date range overlaps with timetable range. Timetable: ${sd.toISOString().split('T')[0]} - ${ed.toISOString().split('T')[0]}. Preferred: ${preferredRanges.join(", ")}`;
    },
  };

  constructor(
    private fb: FormBuilder,
    private timetableService: TimetableService,
    private router: Router,
    private modalService: NgbModal
  ) {
    this.generateTimetableForm = this.fb.group({
      startDate: ['', [Validators.required, this.dateValidator()]],
      endDate: ['', [Validators.required, this.dateValidator()]],
      proposalCsv: [null, [Validators.required]],
      flightOn: [false],
      createdBy: ['', [Validators.required]],
      // keep a formarray for proposals for validity
      proposals: this.fb.array([])
      // schedulingMethod control below:
    }, {
      validators: [this.dateRangeValidator]
    });

    // Add scheduling method control separately (not nested) so it's visible in step 3
    this.generateTimetableForm.addControl('schedulingMethod', this.fb.control('genetic_algorithm', Validators.required));
  }

  ngOnInit(): void {
    // Recompute remainingHours whenever startDate/endDate changes
    this.formChangesSub = this.generateTimetableForm.valueChanges.subscribe(() => {
      this.recomputeRemainingHours();
    });

    const savedCreatedBy = localStorage.getItem(this.CREATED_BY_STORAGE_KEY);
    if (savedCreatedBy) {
      this.generateTimetableForm.patchValue({ createdBy: savedCreatedBy });
    }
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

  /* -------------------------
     File handling (CSV)
  ------------------------- */

  /** Called when file input changes */
  handleCsvUpload(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) {
      this.csvError = 'Please upload a CSV file.';
      this.generateTimetableForm.patchValue({ proposalCsv: null });
      return;
    }

    const file = input.files[0];
    this.csvError = null;
    this.generateTimetableForm.patchValue({ proposalCsv: file });

    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      transformHeader: h => h.trim(),
      complete: (result) => {
        if (result.errors.length > 0) {
          console.error(result.errors);
          this.csvError = 'Failed to parse CSV file.';
          this.clearFileInput();
          return;
        }

        const rows = result.data as any[];
        if (!rows || rows.length === 0) {
          this.csvError = 'CSV is empty.';
          this.clearFileInput();
          return;
        }

        // Header from first row
        const header = rows[0];

        // Alias helper
        const mapKey = (r: any, keys: string[]) => {
          for (const k of keys) if (k in r) return r[k];
          return undefined;
        };

        // Required base columns
        const required = [
          ['id'], ['description'], ['proposal_id'], ['owner_email'],
          ['instrument_product'], ['instrument_integration_time'],
          ['instrument_band'], ['instrument_pool_resources'],
          ['lst_start', 'lst_start_time'],
          ['lst_start_end', 'lst_start_end_time'],
          ['simulated_duration'],
          ['night_obs'], ['avoid_sunrise_sunset'],
          ['minimum_antennas'], ['general_comments'],
          ['preferred_dates_start_date'],
          ['preferred_dates_end_date']
        ];

        const missing: string[] = [];
        for (const group of required) {
          if (!group.some(k => k in header)) missing.push(group[0]);
        }

        if (missing.length > 0) {
          this.csvError = `Missing required columns: ${missing.join(', ')}`;
          this.clearFileInput();
          return;
        }

        const allKeys = Object.keys(header);

        // Detect start/end cols (simple)
        const prefStartCols = allKeys.filter(k =>
          k.toLowerCase().includes("preferred_dates") && k.endsWith("_start_date")
        );

        const prefEndCols = allKeys.filter(k =>
          k.toLowerCase().includes("preferred_dates") && k.endsWith("_end_date")
        );

        // Extract preferred dates
        const extractPreferredDates = (row: any) => {
          const starts: Date[] = [];
          const ends: Date[] = [];

          for (const c of prefStartCols) {
            const v = row[c];
            if (v && String(v).trim() !== "") starts.push(new Date(v));
          }

          for (const c of prefEndCols) {
            const v = row[c];
            if (v && String(v).trim() !== "") ends.push(new Date(v));
          }

          return { starts, ends };
        };

        // Parse Proposal[]
        this.proposals = rows.map(r => {
          const bool = (v: any) => ['1','yes','true'].includes(String(v).toLowerCase());

          const { starts, ends } = extractPreferredDates(r);

          // Log proposals with preferred dates
          if (starts.length > 0 || ends.length > 0) {
            console.log("Proposal with preferred dates detected:", {
              id: r.id,
              starts,
              ends
            });
          }

          return {
            id: Number(mapKey(r, ['id'])) || 0,
            description: String(mapKey(r, ['description']) ?? ''),
            proposal_id: String(mapKey(r, ['proposal_id']) ?? ''),
            owner_email: String(mapKey(r, ['owner_email']) ?? ''),
            instrument_product: String(mapKey(r, ['instrument_product']) ?? ''),
            instrument_integration_time: Number(mapKey(r, ['instrument_integration_time'])) || 0,
            instrument_band: String(mapKey(r, ['instrument_band']) ?? ''),
            instrument_pool_resources: String(mapKey(r, ['instrument_pool_resources']) ?? ''),
            instrument_center_freq: String(mapKey(r, ['instrument_center_freq']) ?? ''),
            lst_start_time: String(mapKey(r, ['lst_start', 'lst_start_time']) ?? ''),
            lst_start_end_time: String(mapKey(r, ['lst_start_end', 'lst_start_end_time']) ?? ''),
            simulated_duration: Number(mapKey(r, ['simulated_duration'])) || 0,

            night_obs: bool(mapKey(r, ['night_obs'])),
            avoid_sunrise_sunset: bool(mapKey(r, ['avoid_sunrise_sunset'])),
            minimum_antennas: Number(mapKey(r, ['minimum_antennas'])) || 0,
            general_comments: String(mapKey(r, ['general_comments']) ?? ''),

            preferred_dates_start_date: starts,
            preferred_dates_end_date: ends,

            avoid_dates_start_date: [],
            avoid_dates_end_date: [],

            score: 0,
            scheduled_start_datetime: null,
            build_time: 0
          } as Proposal;
        });

        // init selection array (none selected) and set FormArray
        this.proposalsSelection = new Array(this.proposals.length).fill(true); // TODO: temporary fix for MLOPS-129
        this.rebuildProposalsFormArray();

        // Auto-select proposals until capacity is reached (makes UI friendly)
        // this.autoSelectUntilLimit(); // TODO: temporary fix for MLOPS-129

        // ensure UI step visibility updated
        this.showProposalsList = true;
        this.recomputeRemainingHours();
      },
      error: (err) => {
        console.error(err);
        this.csvError = 'Error reading CSV file.';
        this.clearFileInput();
      }
    });
  }

  isSchedulable(index: number) {
    const p = this.proposals[index];
    const reasons: any = {};

    if (!p) {
      return { schedulable: true, reasons };
    }

    Object.entries(this.schedulabilityRules).forEach(
      ([key, ruleFn]) => {
        const reason = ruleFn(p);
        if (reason) {
          reasons[key] = reason;
        }
      }
    );

    return {
      schedulable: Object.keys(reasons).length === 0,
      reasons,
    };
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
    this.step = 2;
    // validate dates and csv presence first
    if (this.generateTimetableForm.invalid) {
      this.generateTimetableForm.markAllAsTouched();
      return;
    }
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
    this.step = 4;
    // require at least one selected and non-negative remainingHours
    if (!this.proposalsSelection.includes(true)) {
      alert('Please select at least one proposal.');
      return;
    }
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
    this.generateTimetableForm.patchValue({ schedulingMethod: 'genetic_algorithm' });
    this.proposals = [];
    this.proposalsSelection = [];
    this.showProposalsList = false;
    this.showModelSelection = false;
    this.remainingHours = 0;
    this.csvError = null;
    // clear file input
    this.clearFileInput();
  }

  /* -------------------------
     Submit / generate
  ------------------------- */

  async generateTimetable(): Promise<void> {
    if (this.generateTimetableForm.invalid) {
      this.generateTimetableForm.markAllAsTouched();
      return;
    }
    if (!this.proposalsSelection.includes(true)) {
      alert('Please select at least one proposal before generating.');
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
    
    // Generate unavailable times from the UI generators
    for (const generator of this.unavailableTimeGenerators) {
      const generatedTimes = generateRepeatedUnavailableTimes(generator, new Date(startDate), new Date(endDate));
      unavailableTimes.push(...generatedTimes);
    }

    const timetableData: TimetableModel = {
      name: '',
      start_date: this.generateTimetableForm.get('startDate')?.value,
      end_date: this.generateTimetableForm.get('endDate')?.value,
      unavailable_times: unavailableTimes.map(ut => unavailableTimeToUnavailableTimeModel(ut)),
      proposals: selectedProposals,
      scheduling_method: this.generateTimetableForm.get('schedulingMethod')?.value ?? 'genetic_algorithm',
      created_by: this.generateTimetableForm.get('createdBy')?.value,
      csv_filename: this.generateTimetableForm.get('proposalCsv')?.value?.name ?? '',
      status: "pending",
    };

    // call backend
    this.timetableService.postTimetable(timetableData).subscribe({
      next: (timetable) => {
        // reset UI state then navigate
        this.isLoading = false;
        // clear selections
        this.proposalsSelection = new Array(this.proposals.length).fill(false);
        localStorage.setItem(this.CREATED_BY_STORAGE_KEY, timetableData.created_by ?? '');
        this.generateTimetableForm.reset();
        this.generateTimetableForm.patchValue({ schedulingMethod: 'genetic_algorithm', createdBy: timetableData.created_by ?? '' });
        this.clearFileInput();

        // confirm and navigate immediately
        if (confirm('Timetable generated successfully. Open it now?')) {
          this.router.navigate(['user', 'timetables', timetable.id, 'details']);
        }
      },
      error: (err) => {
        console.error('Generate error:', err);
        alert('Failed to generate timetable. See console for details.');
        this.isLoading = false;
      }
    });
  }
}
