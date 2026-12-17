import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { TimetableModel } from '../interfaces/timetable-model';
import { TimetableVisibility } from '../interfaces/timetable-visibility';
import { ProposalModel } from '../interfaces/proposal-model';
import { UnscheduledReasonsModel } from '../interfaces/unscheduled-reason';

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

  getTimetableCount(): Observable<number> {
    return this.httpClient.get<number>(`${this.url}count`, this.requestOptions);
  }

  getTimetable(timetableId: number): Observable<TimetableModel> {
    return this.httpClient.get<TimetableModel>(`${this.url}${timetableId}`, this.requestOptions);
  }

  getTimetables(page: number, pageSize: number): Observable<TimetableModel[]> {
    return this.httpClient.get<TimetableModel[]>(this.url, {
      ...this.requestOptions,
      params: {
        page,
        page_size: pageSize,
      }
    });
  }

getObservationsAPI(obsStartDate: string, obsEndDate: string, states: string[], size?: number | null): Observable<ProposalModel[]> {
  const params = {
    start_date: obsStartDate,
    end_date: obsEndDate,
    state: states,
    size: size ?? '',
  };

  return this.httpClient.get<ProposalModel[]>(`${this.url}observations`, {
    withCredentials: true,
    params,
  });
}

  renameTimetable(timetableId: number, timetableName: string): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>( `${this.url}rename/${timetableId}`, {timetable_name: timetableName}, this.requestOptions);
  }

  exportObservationToOPT(timetableId: number, observationId: number): Observable<void> {
    return this.httpClient.post<void>(`${this.url}optexport/${timetableId}/${observationId}`, null, this.requestOptions);
  }

  getUnscheduledReasons(timetableId: number, observationId: number): Observable<UnscheduledReasonsModel> {
    return this.httpClient.get<UnscheduledReasonsModel>(`${this.url}${timetableId}/unscheduled_reasons/${observationId}`, this.requestOptions);
  }

  updateTimetableVisibility(timetableId: number, isPublic: TimetableVisibility): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}visibility/${timetableId}`, {is_public: isPublic}, this.requestOptions);
  }

  rerunTimetable(timetable: TimetableModel): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}rerun/${timetable.id}`, timetable, this.requestOptions);
  }

  addObservationsToTimetable(timetableId: number, timetable: TimetableModel, addedSource: string): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}${timetableId}`, timetable, {...this.requestOptions, params: {added_source: addedSource}});
  }

  deleteTimetable(timetableId: number): Observable<TimetableModel> {
    return this.httpClient.delete<TimetableModel>(`${this.url}${timetableId}`, this.requestOptions);
  }
}
