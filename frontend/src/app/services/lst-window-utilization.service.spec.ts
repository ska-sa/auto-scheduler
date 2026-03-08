import { TestBed } from '@angular/core/testing';

import { LSTWindowUtilizationService } from './lst-window-utilization.service';

describe('LSTWindowUtilizationService', () => {
  let service: LSTWindowUtilizationService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(LSTWindowUtilizationService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
