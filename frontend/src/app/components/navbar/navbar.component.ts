import { CommonModule, NgClass } from '@angular/common';
import { Component, OnInit, ChangeDetectionStrategy } from '@angular/core';
import { ActivatedRoute, ParamMap, Router, RouterLink } from '@angular/router';
import { AuthService, User } from '../../services/auth.service';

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
        console.log(error);
      }
    });

    this.authService.getCurrentUser().subscribe({
      next: user => this.user = user,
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
