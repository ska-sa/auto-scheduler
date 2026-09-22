import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { TimetableModel } from '../interfaces/timetable-model';
import { Proposal } from '../interfaces/proposal';

@Injectable({
  providedIn: 'root'
})
export class TimetableService {
  url: string = `${environment.apiBaseURL}timetables/`;
  headers: HttpHeaders = new HttpHeaders({
      'Content-Type': 'application/json'
    });
  requestOptions = {
    headers: this.headers,
    withCredentials: true
  };
  constructor(private httpClient: HttpClient) { }

  postTimetable(timetable: TimetableModel): Observable<null> {
    return this.httpClient.post<null>(this.url, timetable, this.requestOptions);
  }

  getTimetable(timetableId: number): Observable<TimetableModel> {
    return this.httpClient.get<TimetableModel>(`${this.url}${timetableId}`, this.requestOptions);
  }

  getTimetables(): Observable<TimetableModel[]> {
    return this.httpClient.get<TimetableModel[]>(this.url, this.requestOptions);
  }

  renameTimetable(timetableId: number, timetableName: string): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>( `${this.url}rename/${timetableId}`, {timetable_name: timetableName}, this.requestOptions);
  }

  rerunTimetable(timetable: TimetableModel): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}rerun/${timetable.id}`, timetable, this.requestOptions);
  }

  addObservationsToTimetable(timetableId: number, proposals: Proposal[], timetable: TimetableModel): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}${timetable.id}`, {timetable: timetable}, this.requestOptions);
  }

  deleteTimetable(timetableId: number): Observable<TimetableModel> {
    return this.httpClient.delete<TimetableModel>(`${this.url}${timetableId}`, this.requestOptions);
  }
}
