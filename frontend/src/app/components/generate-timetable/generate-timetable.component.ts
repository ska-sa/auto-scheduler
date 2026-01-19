import { Component, ElementRef, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { AbstractControl, FormArray, FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, ValidatorFn, Validators } from '@angular/forms';
import { TimetableService } from '../../services/timetable.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { Proposal } from '../../interfaces/proposal';
import Papa from 'papaparse';
import { Subscription } from 'rxjs';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-generate-timetable',
  templateUrl: './generate-timetable.component.html',
  styleUrls: ['./generate-timetable.component.css'],
  imports: [
    RouterOutlet,
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
  ]
})
export class GenerateTimetableComponent implements OnInit, OnDestroy {
  @ViewChild('fileInput') fileInput!: ElementRef<HTMLInputElement>;

  // proposals loaded from CSV
  proposals: Proposal[] = [];
  // checkbox state per proposal (true = selected)
  proposalsSelection: boolean[] = [];
  remainingHours: number = 0.0;

  // reactive form
  generateTimetableForm: FormGroup;

  // UI state
  isLoading = false;
  showProposalsList = false;
  showModelSelection = false;
  csvError: string | null = null;

  formChangesSub?: Subscription;

  // Step
  step: number = 1;

  constructor(
    private fb: FormBuilder,
    private timetableService: TimetableService,
    private router: Router
  ) {
    this.generateTimetableForm = this.fb.group({
      startDate: ['', [Validators.required, this.dateValidator()]],
      endDate: ['', [Validators.required, this.dateValidator()]],
      proposalCsv: [null, [Validators.required]],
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
          this.csvError = 'Failed to parse CSV file.';
          console.error('Papa parse errors:', result.errors);
          this.clearFileInput();
          return;
        }

        const rows = result.data as any[];
        if (!rows || rows.length === 0) {
          this.csvError = 'CSV is empty.';
          this.clearFileInput();
          return;
        }

        // Accept multiple alternative column names: lst_start / lst_start_time etc.
        const mapKey = (r: any, keys: string[]) => {
          for (const k of keys) {
            if (k in r) return r[k];
          }
          return undefined;
        };

        // required columns (allow some aliases)
        const headerRow = rows[0];
        const missing: string[] = [];
        const required = [
          ['id'],
          ['description'],
          ['proposal_id'],
          ['owner_email'],
          ['instrument_product'],
          ['instrument_integration_time'],
          ['instrument_band'],
          ['instrument_pool_resources'],
          ['lst_start', 'lst_start_time'],
          ['lst_start_end', 'lst_start_end_time'],
          ['simulated_duration'],
          ['night_obs'],
          ['avoid_sunrise_sunset'],
          ['minimum_antennas'],
          ['general_comments']
        ];

        for (const alt of required) {
          if (!alt.some(k => (k in headerRow))) missing.push(alt[0]);
        }
        if (missing.length > 0) {
          this.csvError = `Missing required columns: ${missing.join(', ')}`;
          this.clearFileInput();
          return;
        }

        // Map rows → Proposal[]
        this.proposals = rows.map(r => {
          // support 'yes'/'no' or 'true'/'false'
          const toBool = (v: any) => {
            if (v === undefined || v === null) return false;
            const s = String(v).trim().toLowerCase();
            return s === 'true' || s === 'yes' || s === '1';
          };

          // Parse preferred dates
          let preferred_dates_start_date = []
          let preferred_dates_end_date = []
          for (let i = 0; i <= 25; ++i) {

            // preferred date headings are formatted as "preferred_dates_start_date, preferred_dates_1_start_date, preferred_dates_2_start_date" etc
            // and same for end dates
            let idx_string: string = "";
            if (i > 0) {
              idx_string = `${i}_`;
            }

            const start_date = String(mapKey(r, [`preferred_dates_${idx_string}start_date`]) ?? '');
            const end_date = String(mapKey(r, [`preferred_dates_${idx_string}end_date`]) ?? '');

            if (start_date !== '' && end_date !== '') {
              preferred_dates_start_date.push(new Date(start_date));
              preferred_dates_end_date.push(new Date(end_date));
            }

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
            simulated_duration: Number(mapKey(r, ['simulated_duration'])) || 0, // seconds
            night_obs: toBool(mapKey(r, ['night_obs'])),
            avoid_sunrise_sunset: toBool(mapKey(r, ['avoid_sunrise_sunset'])),
            minimum_antennas: Number(mapKey(r, ['minimum_antennas'])) || 0,
            general_comments: String(mapKey(r, ['general_comments']) ?? ''),

            prefered_dates_start_date: preferred_dates_start_date,
            prefered_dates_end_date: preferred_dates_end_date,
            avoid_dates_start_date: [],
            avoid_dates_end_date: [],

            score: 0,
            scheduled_start_datetime: null
          } as Proposal;
        });

        // init selection array (none selected) and set FormArray
        this.proposalsSelection = new Array(this.proposals.length).fill(true); // TODO: temporary fix for MLOPS-129
        this.rebuildProposalsFormArray();

        // Auto-select proposals until capacity is reached (makes UI friendly)
        // this.autoSelectUntilLimit(); // TODO: temporary fix for MLOPS-129

        // ensure UI step visibility updated
        this.showProposalsList = true;

        // recompute remaining
        this.recomputeRemainingHours();
      },
      error: (err) => {
        console.error(err);
        this.csvError = 'Error reading CSV file.';
        this.clearFileInput();
      }
    });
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
        break;
      }
    }

    this.recomputeRemainingHours();
  }

  /** total seconds of currently selected proposals */
  totalSelectedSeconds(): number {
    return this.proposals.reduce((acc, p, i) => acc + (this.proposalsSelection[i] ? p.simulated_duration : 0), 0);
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

  // Next from proposals -> model selection
  step2Next(): void {
    this.step = 3;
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
      .filter(x => this.proposalsSelection[x.idx])
      .map(x => {
        const p = x.p;
        return {
          id: String(p.id),
          description: p.description,
          proposal_id: p.proposal_id,
          owner_email: p.owner_email,
          instrument_product: p.instrument_product,
          instrument_integration_time: String(p.instrument_integration_time),
          instrument_band: p.instrument_band,
          instrument_pool_resources: p.instrument_pool_resources,
          instrument_center_freq: p.instrument_center_freq,
          lst_start: p.lst_start_time,
          lst_start_end: p.lst_start_end_time,
          simulated_duration: String(p.simulated_duration),
          night_obs: p.night_obs ? 'yes' : 'no',
          avoid_sunrise_sunset: p.avoid_sunrise_sunset ? 'yes' : 'no',
          minimum_antennas: String(p.minimum_antennas),
          general_comments: p.general_comments,
          preferred_dates_start_date: p.prefered_dates_start_date,
          preferred_dates_end_date: p.prefered_dates_end_date,
          scheduled_start_datetime: ''
        } as any;
      });

    const timetableData: TimetableModel = {
      name: '',
      start_date: this.generateTimetableForm.get('startDate')?.value,
      end_date: this.generateTimetableForm.get('endDate')?.value,
      proposals: selectedProposals,
      scheduling_method: this.generateTimetableForm.get('schedulingMethod')?.value ?? 'genetic_algorithm'
    };

    // call backend
    this.timetableService.postTimetable(timetableData).subscribe({
      next: (timetable) => {
        // reset UI state then navigate
        this.isLoading = false;
        // clear selections
        this.proposalsSelection = new Array(this.proposals.length).fill(false);
        this.generateTimetableForm.reset();
        this.generateTimetableForm.patchValue({ schedulingMethod: 'genetic_algorithm' });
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
