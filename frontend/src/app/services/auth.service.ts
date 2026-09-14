import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface User {
  id: string;
  username?: string;
  email?: string;
  first_name?: string;
  last_name?: string;
  name?: string;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  private authUrl = environment.apiBaseURL.replace(/\/api\/v1\/?$/, '') + '/auth';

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
    );
  }
}
