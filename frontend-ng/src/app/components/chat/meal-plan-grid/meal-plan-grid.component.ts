import { Component, input } from '@angular/core';
import { MealPlan } from '../../../models';

@Component({
  selector: 'app-meal-plan-grid',
  standalone: true,
  imports: [],
  templateUrl: './meal-plan-grid.component.html',
  styleUrl: './meal-plan-grid.component.scss'
})
export class MealPlanGridComponent {
  mealPlan = input.required<MealPlan>();

  readonly days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  mealFor(day: string): string {
    const entry = this.mealPlan()[day];
    if (!entry) return '—';
    if (typeof entry === 'object') {
      return entry['dinner'] || entry['lunch'] || entry['breakfast'] || '—';
    }
    return String(entry);
  }
}
