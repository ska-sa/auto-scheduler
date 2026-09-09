import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { GenerateTimetableComponent } from './generate-timetable.component';
import { AuthService } from '../../services/auth.service';

describe('GenerateTimetableComponent', () => {
  let component: GenerateTimetableComponent;
  let fixture: ComponentFixture<GenerateTimetableComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GenerateTimetableComponent],
      providers: [
        {
          provide: AuthService,
          useValue: {
            getCurrentUser: () => of({ name: 'Test User' })
          }
        }
      ]
    })
    .compileComponents();

    fixture = TestBed.createComponent(GenerateTimetableComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
