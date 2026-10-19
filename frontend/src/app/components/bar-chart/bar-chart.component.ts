
import { Component, Input, OnChanges, OnInit, SimpleChanges, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CanvasJSAngularChartsModule } from '@canvasjs/angular-charts';
import { LSTWindowUtilization, LSTWindowUtilizationResponse } from '../../interfaces/lst-window-utilization';
import { LSTWindowUtilizationService } from '../../services/lst-window-utilization.service';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-bar-chart',
  imports: [
    FormsModule,
    CanvasJSAngularChartsModule
],
  templateUrl: './bar-chart.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './bar-chart.component.css'
})
export class BarChartComponent implements OnInit, OnChanges {
  windowSizeOptions: number[] = [30, 45, 60, 75, 90, 120, 180, 240, 360, 480, 720, 1436]; 
  selectedWindowMinutes: number = 60;
  viewOptions: string[] = ['Combined', 'Day', 'Night'];
  selectedView: string = 'Combined';
  binSizeOptions: string[] = ['Total', 'Month'];
  selectedBinSize: string = 'Total';
  isLoading: boolean = false;
  selectedBinIdx: number = 0;

  binValues: number [] = [];
  binLabels: string[] = [];
  LSTWindowsUtilization: LSTWindowUtilization[][] = [];
  chartOptions: any = {};

  @Input() timetableModelId: number | null = null;

  constructor(private LSTWindowsUtilizationService: LSTWindowUtilizationService) { }

  ngOnInit(): void {
    this.loadWindows();
  }

  onOptionsChange(): void {
    this.loadWindows();
  }

  onViewChange(): void {
    this.isLoading = true;
    setTimeout(() => {
      this.buildChart();
      this.isLoading = false; // Recreates a fresh chart instance
    }, 10);
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['timetableModelId'] && !changes['timetableModelId'].firstChange) {
      this.loadWindows();
    }
  }

  loadWindows(): void {
    this.isLoading = true;
    if (this.timetableModelId) {
      this.LSTWindowsUtilizationService.getLstWindowsUtilization(
        this.timetableModelId,
        this.selectedWindowMinutes * 60,
        this.selectedBinSize,
      ).subscribe({
        next: (data: LSTWindowUtilizationResponse) => {
          this.LSTWindowsUtilization = data.utilization_windows;
          this.binLabels = data.bin_labels;
          this.binValues = [...Array(data.bin_labels.length).keys()];
          if (this.selectedBinSize === "Total") {
            this.selectedBinIdx = 0;
          }
          this.buildChart();
          this.isLoading = false;
        },
        error: (error: Error) => {
          if (!environment.production) {
            console.error('Failed to load LST window utilization ', error);
          }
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

  private getDataForView(w: LSTWindowUtilization): { scheduled: number; duration: number } {
    switch (this.selectedView) {
      case 'Day': return {
        scheduled: w.day_scheduled,
        duration: w.day_duration - w.day_unavailable,
      };
      case 'Night': return {
        scheduled: w.night_scheduled,
        duration: w.night_duration - w.night_unavailable,
      };
      default: return {
        scheduled: w.day_scheduled + w.night_scheduled,
        duration: (w.day_duration + w.night_duration) - (w.day_unavailable + w.night_unavailable),
      };
    }
  }

  private buildChart(): void {
    const titleSuffix = this.selectedView === 'Combined' ? '' : ` - ${this.selectedView} Only`;

    this.chartOptions = {
      animationEnabled: true,
      exportEnabled: true,
      backgroundColor: '#ffffff',
      title: {
        text: `LST Windows Utilization${titleSuffix} (${this.binLabels[this.selectedBinIdx]})`,
        fontSize: 24,
        fontWeight: 'bold',
        fontFamily: 'Arial, Helvetica, sans-serif',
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
        fontFamily: 'Arial, Helvetica, sans-serif',
      },
      data: [
        {
          type: 'stackedColumn',
          name: 'Used Time',
          showInLegend: true,
          color: '#7dd3fc',
          dataPoints: this.LSTWindowsUtilization[this.selectedBinIdx].map(w => {
            const { scheduled, duration } = this.getDataForView(w);
            return {
              label: `${w.start.substring(0, 5)} - ${w.end.substring(0, 5)}`,
              y: this.toMinutes(scheduled),
              percent: this.toPercent(scheduled, duration),
            };
          }),
        },
        {
          type: 'stackedColumn',
          name: 'Unused Time',
          showInLegend: true,
          color: '#e0f2fe',
          dataPoints: this.LSTWindowsUtilization[this.selectedBinIdx].map(w => {
            const { scheduled, duration } = this.getDataForView(w);
            return {
              label: `${w.start.substring(0, 5)} - ${w.end.substring(0, 5)}`,
              y: this.toMinutes(duration - scheduled),
              percent: this.toPercent(duration - scheduled, duration),
            };
          }),
        },
      ],
    };
  }
}
