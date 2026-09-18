import { TestBed } from '@angular/core/testing';

import { AuthService } from './auth.service';
import { provideHttpClient } from '@angular/common/http';

describe('AuthService', () => {
  let service: AuthService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient()]
    });
    service = TestBed.inject(AuthService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('should check timetable permissions', () => {
    const softwareUser = {
      id: 'software-user',
      roles: ['timetable-read', 'timetable-create']
    };

    expect(service.canReadTimetables(softwareUser)).toBeTrue();
    expect(service.canCreateTimetable(softwareUser)).toBeTrue();
    expect(service.canUpdateTimetable(softwareUser)).toBeFalse();
    expect(service.canDeleteTimetable(softwareUser)).toBeFalse();
  });
});
