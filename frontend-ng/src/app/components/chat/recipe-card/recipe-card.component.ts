import { Component, input, output } from '@angular/core';
import { Recipe } from '../../../models';

@Component({
  selector: 'app-recipe-card',
  standalone: true,
  imports: [],
  templateUrl: './recipe-card.component.html',
  styleUrl: './recipe-card.component.scss'
})
export class RecipeCardComponent {
  recipe     = input.required<Recipe>();
  viewFull   = output<Recipe>();
  askNutrition = output<string>();
}
