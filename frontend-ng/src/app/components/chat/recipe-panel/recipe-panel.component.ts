import { Component, input, output } from '@angular/core';
import { Recipe } from '../../../models';
import { RecipeCardComponent } from '../recipe-card/recipe-card.component';

@Component({
  selector: 'app-recipe-panel',
  standalone: true,
  imports: [RecipeCardComponent],
  templateUrl: './recipe-panel.component.html',
  styleUrl: './recipe-panel.component.scss'
})
export class RecipePanelComponent {
  recipe = input<Recipe | null>(null);
  closed = output<void>();
  askNutrition = output<string>();
}
