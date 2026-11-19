import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { TimetableModel } from '../interfaces/timetable-model';
import { TimetableVisibility } from '../interfaces/timetable-visibility';
import { Proposal } from '../interfaces/proposal';
import { ProposalModel } from '../interfaces/proposal-model';

@Injectable({
  providedIn: 'root'
})
export class TimetableService {
  url: string = `${environment.apiBaseURL}timetables/`;
  optObs: string = `${environment.optURL}`
  optObsApiKey: string =`${environment.optObsApiKey}`
  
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

  getObservationsAPI(obsStartDate: string, obsEndDate: string, states: string[], size: string): Observable<Proposal[]> {
    return this.httpClient.get<Proposal[]>(
     `${this.url}observations`, {
        withCredentials: true,
        params: {
          start_date: obsStartDate,
          end_date: obsEndDate,
          state: states,
          size,
        },
      }
    );
  }

  renameTimetable(timetableId: number, timetableName: string): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>( `${this.url}rename/${timetableId}`, {timetable_name: timetableName}, this.requestOptions);
  }

  updateTimetableVisibility(timetableId: number, isPublic: TimetableVisibility): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}visibility/${timetableId}`, {is_public: isPublic}, this.requestOptions);
  }

  rerunTimetable(timetable: TimetableModel): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}rerun/${timetable.id}`, timetable, this.requestOptions);
  }

  addObservationsToTimetable(timetableId: number, timetable: TimetableModel, addedCsvFilename: string): Observable<TimetableModel> {
    return this.httpClient.patch<TimetableModel>(`${this.url}${timetableId}`, timetable, {...this.requestOptions, params: {added_csv_filename: addedCsvFilename}});
  }

  deleteTimetable(timetableId: number): Observable<TimetableModel> {
    return this.httpClient.delete<TimetableModel>(`${this.url}${timetableId}`, this.requestOptions);
  }
}
