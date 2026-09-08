import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { LSTWindowUtilizationResponse } from '../interfaces/lst-window-utilization';

@Injectable({
  providedIn: 'root'
})
export class LSTWindowUtilizationService {
  url: string = `${environment.apiBaseURL}timetables`;
  headers: HttpHeaders = new HttpHeaders({ 'Content-Type': 'application/json' });

  constructor(private httpClient: HttpClient) { }

  getLstWindowsUtilization(timetableId: number, lstWindowDuration: number, groupBy: string): Observable<LSTWindowUtilizationResponse> {
    return this.httpClient.get<LSTWindowUtilizationResponse>(
      `${this.url}/${timetableId}/lst_windows_utilization`,
      {
        headers: this.headers,
        params: { lst_window_duration: lstWindowDuration, group_by: groupBy },
        withCredentials: true
      }
    );
  }
}
