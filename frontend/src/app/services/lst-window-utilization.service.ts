import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { LSTWindowUtilization } from '../interfaces/lst-window-utilization';

@Injectable({
  providedIn: 'root'
})
export class LSTWindowUtilizationService {
  url: string = `http://${environment.host}:${environment.port}/api/v1/timetables`;
  headers: HttpHeaders = new HttpHeaders({ 'Content-Type': 'application/json' });

  constructor(private httpClient: HttpClient) { }

  getLstWindowsUtilization(timetableId: number, lstWindowDuration: number): Observable<LSTWindowUtilization[]> {
    return this.httpClient.get<LSTWindowUtilization[]>(
      `${this.url}/${timetableId}/lst_windows_utilization`,
      { headers: this.headers, params: { lst_window_duration: lstWindowDuration } }
    );
  }
}
