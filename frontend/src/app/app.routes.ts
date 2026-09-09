import { Routes } from '@angular/router';
import { UserComponent } from './components/user/user.component';
import { TimetablesComponent } from './components/timetables/timetables.component';
//import { EditTimetableComponent } from './components/edit-timetable/edit-timetable.component';
import { GenerateTimetableComponent } from './components/generate-timetable/generate-timetable.component';
import { timetableGuard } from './guards/timetable.guard';
import { TimetableDetailsComponent } from './components/timetable-details/timetable-details.component';
import { LandingComponent } from './components/landing/landing.component';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
    {
        path: '',
        component: LandingComponent
    },
    {
        path: 'user',
        component: UserComponent,
        canActivate: [authGuard],
        children: [
            {
                path: '',
                redirectTo: 'timetables',
                pathMatch: 'full'
            },
            {
                path: 'timetables',
                component: TimetablesComponent
            },
            {
                path: 'timetables/:id/details',
                component: TimetableDetailsComponent,
                canActivate: [timetableGuard]
            },
            {
                path: 'timetables/generate',
                component: GenerateTimetableComponent
            },
        ]
    }
];
