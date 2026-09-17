import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { AuthService } from '../services/auth.service';
import { User } from '../interfaces/user';


export const timetableGuard: CanActivateFn = (route, state) => {
  
  if (route.url.toString().includes("/0/")) {
    return false;
  } else { // if id == 0, then bloock access
    //inject(Router).navigate(['user', 'timetables']);
    return true;
  }
};

function permissionGuard(checkPermission: (authService: AuthService, user: User) => boolean) {
  const authService = inject(AuthService);
  const router = inject(Router);

  return authService.getCurrentUser().pipe(
    map(user => checkPermission(authService, user)
      ? true
      : router.createUrlTree(['/user/access-denied'])),
    catchError(() => of(router.createUrlTree(['/'])))
  );
}

export const timetableReadGuard: CanActivateFn = () =>
  permissionGuard(
    (authService, user) => authService.canReadTimetables(user)
  );

export const timetableCreateGuard: CanActivateFn = () =>
  permissionGuard(
    (authService, user) => authService.canCreateTimetable(user)
  );
