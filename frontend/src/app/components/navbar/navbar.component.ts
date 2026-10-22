import { CommonModule, NgClass } from '@angular/common';
import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { ActivatedRoute, ParamMap, Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';
import { User } from '../../interfaces/user';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-navbar',
  imports: [
    RouterLink,
    NgClass,
    CommonModule
  ],
  templateUrl: './navbar.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './navbar.component.css'
})
export class NavbarComponent implements OnInit{
  id: number | null = null;
  user: User | null = null;
  canReadTimetables = false;

  constructor(
    public router: Router,
    private activatedRoute: ActivatedRoute,
    private authService: AuthService,
  ) {}

  ngOnInit(): void {
    this.activatedRoute.queryParamMap.subscribe({
      next: (paramMap: ParamMap) => {
        this.id = Number(paramMap.get('id'));
      },
      error: (error: Error) => {
          if (!environment.production) {
            console.error('Failed to read timetable ID:', error);
          }
      }
    });

    this.authService.getCurrentUser().subscribe({
      next: user => {
        this.user = user;
        this.canReadTimetables = this.authService.canReadTimetables(user);
      },
      error: () => this.user = null
    });
  }

  isActiveRoute(route: string): boolean {
    return this.router.url.includes(route);
  }

  logout(): void {
    this.authService.logout();
  }
}
