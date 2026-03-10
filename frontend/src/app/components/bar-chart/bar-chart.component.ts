import { CommonModule } from '@angular/common';
import { Component, Input, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CanvasJSAngularChartsModule } from '@canvasjs/angular-charts';
import { LSTWindowUtilization } from '../../interfaces/lst-window-utilization';
import { LSTWindowUtilizationService } from '../../services/lst-window-utilization.service';

@Component({
  selector: 'app-bar-chart',
  imports: [
    CommonModule,
    FormsModule,
    CanvasJSAngularChartsModule,
  ],
  templateUrl: './bar-chart.component.html',
  styleUrl: './bar-chart.component.css'
})
export class BarChartComponent implements OnInit {
  windowSizeOptions: number[] = [30, 45, 60, 75, 90, 120];
  selectedWindowMinutes: number = 60;
  isLoading: boolean = false;

  LSTWindowsUtilization: LSTWindowUtilization[] = [];

  chartOptions: any = {};

  @Input() timetableModelId: number | null = null;

  constructor(private LSTWindowsUtilizationService: LSTWindowUtilizationService) {}

  ngOnInit(): void {
    this.loadWindows();
  }

  onWindowSizeChange(): void {
    this.loadWindows();
  }

  loadWindows(): void {
    this.isLoading = true;
    if(this.timetableModelId) {
      this.LSTWindowsUtilizationService.getLstWindowsUtilization(this.timetableModelId, this.selectedWindowMinutes * 60).subscribe({
        next: (LSTWindowsUtilization: LSTWindowUtilization[]) => {
          this.LSTWindowsUtilization = LSTWindowsUtilization;
          console.log('LST Windows Utilization loaded successfully', LSTWindowsUtilization);
          this.buildChart();
          this.isLoading = false;

        },
        error: (error: Error) => {
          console.error('Failed to load LST window utilization', error);
          this.isLoading = false;
        }
      });
    }
  }

  private toMinutes(seconds: number): number {
    return Math.round(seconds / 60);
  }

  private toPercent(part: number, total: number): number {
    return total > 0 ? parseFloat(((part / total) * 100).toFixed(2)) : 0;
  }

  private buildChart(): void {
    this.chartOptions = {
      animationEnabled: true,
      exportEnabled: true,
      backgroundColor: '#ffffff',
      title: {
        text: 'LST Windows Utilization',
        fontSize: 24,
        fontWeight: 'bold',
        titleFontFamily: 'Arial, Helvetica, sans-serif',
        padding: { top: 16, bottom: 16 },
      },
      axisX: {
        title: 'LST Window',
        titleFontSize: 16,
        labelFontSize: 12,
        titleFontFamily: 'Arial, Helvetica, sans-serif',
      },
      axisY: {
        title: 'Time (minutes)',
        titleFontSize: 16,
        labelFontSize: 12,
        titleFontFamily: 'Arial, Helvetica, sans-serif',
        minimum: 0,
      },
      toolTip: {
        shared: true,
        borderColor: '#334155',
        fontColor: '#777777',
        titleFontFamily: 'Arial, Helvetica, sans-serif',
        contentFormatter: (e: any) => {
          let content = `<strong>${e.entries[0].dataPoint.label}</strong><br/>`;
          e.entries.forEach((entry: any) => {
            content += `${entry.dataSeries.name}: ${entry.dataPoint.y} min (${entry.dataPoint.percent}%)<br/>`;
          });
          return content;
        }
      },
      legend: {
        horizontalAlign: 'center',
        verticalAlign: 'bottom',
        fontSize: 16,
      },
      data: [
        {
          type: 'stackedColumn',
          name: 'Used Time',
          showInLegend: true,
          color: '#7dd3fc',         // sky-300 - water/glass blue
          titleFontFamily: 'Arial, Helvetica, sans-serif',
          dataPoints: this.LSTWindowsUtilization.map(w => ({
            label: `${w.start} - ${w.end}`,
            y: this.toMinutes(w.scheduled),
            percent: this.toPercent(w.scheduled, w.duration),
          })),
        },
        {
          type: 'stackedColumn',
          name: 'Unused Time',
          showInLegend: true,
          color: '#e0f2fe',         // sky-100 - frosted glass
          titleFontFamily: 'Arial, Helvetica, sans-serif',
          dataPoints: this.LSTWindowsUtilization.map(w => ({
            label: `${w.start} - ${w.end}`,
            y: this.toMinutes(w.duration - w.scheduled),
            percent: this.toPercent(w.duration - w.scheduled, w.duration),
          })),
        },
      ],
    };
  }
}
