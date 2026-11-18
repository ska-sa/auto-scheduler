import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { User } from '../interfaces/user';

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  private authUrl = environment.apiBaseURL.replace(/\/api\/v1\/?$/, '') + '/auth';
  private currentUser: User | null = null;

  constructor(private http: HttpClient) {}

  login(): void {
    window.location.href = `${this.authUrl}/login`;
  }

  logout(): void {
    window.location.href = `${this.authUrl}/logout`;
  }

  getCurrentUser(): Observable<User> {
    return this.http.get<User>(
      `${this.authUrl}/me`,
      { withCredentials: true }
    ).pipe(tap(user => this.currentUser = user));
  }

  hasRole(role: string, user: User | null = this.currentUser): boolean {
    return user?.roles?.includes(role) ?? false;
  }

  canReadTimetables(user?: User): boolean {
    return this.hasRole('timetable-read', user);
  }

  canCreateTimetable(user?: User): boolean {
    return this.hasRole('timetable-create', user);
  }

  canUpdateTimetable(user?: User): boolean {
    return this.hasRole('timetable-update', user);
  }

  canDeleteTimetable(user?: User): boolean {
    return this.hasRole('timetable-delete', user);
  }

  canExportObservation(user?: User): boolean {
    return this.hasRole('observation-export', user);
  }
}
