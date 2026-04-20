import { Component, input } from '@angular/core';
import { Nutrition } from '../../../models';

@Component({
  selector: 'app-nutrition-block',
  standalone: true,
  imports: [],
  templateUrl: './nutrition-block.component.html',
  styleUrl: './nutrition-block.component.scss'
})
export class NutritionBlockComponent {
  nutrition = input.required<Nutrition>();

  readonly items = [
    { key: 'calories', label: 'Calories', unit: 'kcal' },
    { key: 'protein',  label: 'Protein',  unit: 'g' },
    { key: 'carbs',    label: 'Carbs',    unit: 'g' },
    { key: 'fat',      label: 'Fat',      unit: 'g' },
  ] as const;

  value(key: string): string {
    const v = this.nutrition()[key];
    return v != null ? String(v) : '—';
  }
}
