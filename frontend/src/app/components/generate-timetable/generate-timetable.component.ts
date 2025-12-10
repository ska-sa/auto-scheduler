import { Component } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { ProposalModel } from '../../interfaces/proposal-model';
import { Proposal } from '../../interfaces/proposal';
import { AbstractControl, FormArray, FormBuilder, FormGroup, ReactiveFormsModule, ValidatorFn, Validators } from '@angular/forms';
import { TimetableService } from '../../services/timetable.service';
import { ProposalService } from '../../services/proposal.service';
import { TimetableModel } from '../../interfaces/timetable-model';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { proposalModelToProposal, proposalToProposalModel } from '../../utils';

@Component({
  selector: 'app-generate-timetable',
  imports: [
    RouterOutlet,
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
  ],
  templateUrl: './generate-timetable.component.html',
  styleUrl: './generate-timetable.component.css'
})
export class GenerateTimetableComponent {
  proposals: Proposal[] = [];
  proposalsSelection: boolean[] = [];
  remainingHours: number = 0.0;
  schedulingMethod: string = 'genetic_algorithm';

  generateTimetableForm: FormGroup;

  isLoading: boolean = true;
  showProposalsList: boolean = false;
  showModelSelection: boolean = false;  

  constructor(private formBuilder: FormBuilder, private timetableService: TimetableService, private proposalService: ProposalService, public router: Router) {
    this.generateTimetableForm = this.formBuilder.group({
      startDate: ['', [Validators.required, this.dateValidator()/*, this.startDateValidator()*/]],
      endDate: ['', [Validators.required, this.dateValidator()]],
      proposals: this.formBuilder.array(this.proposals.map(() => this.formBuilder.control(false))),
    }, { validators: [this.dateRangeValidator] });
  }

  ngOnInit(): void {
    this.loadProposals();
    return;
  }

  dateValidator(): ValidatorFn {
    return (control: AbstractControl): { [key: string]: boolean } | null => {
      const dateValue = control.value;
      if (dateValue) {
        const [year, month, day] = dateValue.split('-').map(Number);
        const date = new Date(year, month - 1, day);
        if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day || String(year).length !== 4) {
            return { invalidDate: true }; // Invalid date format
        }
      }
      return null; // Valid date
    }
  }

  startDateValidator(): ValidatorFn {
    return (control: AbstractControl): { [key: string]: any } | null => {
      const nowDate = new Date();
      nowDate.setHours(0, 0, 0, 0); // Set time to midnight for comparison

      const startDateValue = control.value;
      if (startDateValue) {
        const selectedDate = new Date(startDateValue);
        selectedDate.setHours(0, 0, 0, 0); // Set time to midnight for comparison
        return selectedDate < nowDate ? { startDateInvalid: true } : null;
      }
      return null;
    };
  }

  dateRangeValidator(group: FormGroup): { [key: string]: boolean } | null {
    const startDate = group.get('startDate')?.value;
    const endDate = group.get('endDate')?.value;

    if (startDate && endDate) {
      return new Date(endDate) < new Date(startDate) ? { dateRangeInvalid: true } : null;
    }
    return null;
  }

  get proposalsArray(): FormArray {
    return this.generateTimetableForm.get('proposals') as FormArray;
  }

  loadProposals(): void {
    this.proposalService.getProposals().subscribe({
      next: (proposalsData: ProposalModel[]) => {
        this.proposalsSelection = new Array(proposalsData.length).fill(false);
        for (const pd of proposalsData) {
          this.proposals.push(proposalModelToProposal(pd));
        }
        this.isLoading = false;
      },
      error: (error) => {
        console.error('Error loading proposals:', error);
      }
    });
    return;
  }

  addProposal(index: number): void {
    this.proposalsSelection[index] = !this.proposalsSelection[index];
    this.remainingHours -= this.proposals[index].simulated_duration / (60.0 * 60.0);
    return;
  }

  removeProposal(index: number): void {
    this.proposalsSelection[index] = !this.proposalsSelection[index];
    this.remainingHours += this.proposals[index].simulated_duration / (60.0 * 60.0);
    return;
  }

  updateProposalSelection(index: number): void {
    if (!this.proposalsSelection[index]) {
      this.addProposal(index);
    } else {
      this.removeProposal(index);
    }
  }

  cancelTimetableGeneration(): void {
    this.generateTimetableForm.reset();
    this.proposalsSelection.fill(false);
    this.showProposalsList = false;
    return;
  }

  generateTimetable(): void {
    this.isLoading = true;
    const selectedProposals: ProposalModel[] = [];
    this.proposals.forEach((pd, index) => {
      if (this.proposalsSelection[index]) {
        selectedProposals.push(proposalToProposalModel(pd));
      }
    });

    const timetableData: TimetableModel = {
      name: "", // Default name should be an empty str
      start_date: this.generateTimetableForm.get('startDate')?.value,
      end_date: this.generateTimetableForm.get('endDate')?.value,
      proposals: selectedProposals,
      scheduling_method: this.schedulingMethod,
    };

    this.timetableService.postTimetable(timetableData).subscribe({
      next: (timetable: TimetableModel) => {
        this.proposalsSelection = new Array(this.proposals.length).fill(false);
        this.generateTimetableForm.reset();
        this.showProposalsList = false;
        if(confirm("Timetable generated successfully, do you want to open it?")) {
          this.router.navigate(['user', 'timetables', timetable.id, 'details']);
        }
      },
      error: (error: any) => {
        console.error('Error generating timetable:', error);
      }
    });

    this.isLoading = false;
    return;
  }

  next(): void {
    if(this.showProposalsList) {
      this.proposalsSelection.fill(false); // reset proposals selection
    }
    this.showProposalsList = true;
    const startDateString: string = this.generateTimetableForm.get('startDate')?.value ?? 'now';
    const endDateString: string = this.generateTimetableForm.get('endDate')?.value ?? 'now';
    let startDate = new Date(startDateString);
    let endDate = new Date(endDateString);
    startDate.setHours(0, 0, 0, 0);
    endDate.setHours(0, 0, 0, 0);
    this.remainingHours = (endDate.getTime() - startDate.getTime()) / (60 * 60 * 1e3) + 24.0;
    for (let i = 0; i < this.proposalsSelection.length; i++) {
      this.addProposal(i);
      if(this.remainingHours < 0.0) { // If remaining time is negative, remove last proposal to make it positive, and then terminate the loop
        this.removeProposal(i);
        break;
      }
    }
    return;
  }

  nextFromProposals(): void {
    this.showProposalsList = false;
    this.showModelSelection = true;
    return;
  }

  selectModel(model: string): void {
    this.schedulingMethod = model;
    return;
  }
}
