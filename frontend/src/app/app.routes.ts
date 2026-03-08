import { Routes } from '@angular/router';
import { UserComponent } from './components/user/user.component';
import { TimetablesComponent } from './components/timetables/timetables.component';
//import { EditTimetableComponent } from './components/edit-timetable/edit-timetable.component';
import { GenerateTimetableComponent } from './components/generate-timetable/generate-timetable.component';
import { timetableGuard } from './guards/timetable.guard';
import { TimetableViewComponent } from './pages/timetable-view/timetable-view.component';

export const routes: Routes = [
    {
        path: '', redirectTo: 'user/timetables', pathMatch: 'full'
    },
    {
        path: 'user', component: UserComponent, children: [
            {
                path: 'timetables', component: TimetablesComponent
            },
            {
                path: 'timetables/:id/view', component: TimetableViewComponent, canActivate: [timetableGuard]
            },
            /*
            {
                path: 'timetables/:id/edit', component: EditTimetableComponent
            },*/
            {
                path: 'timetables/generate', component: GenerateTimetableComponent
            },
        ]
    }
];
