import { Component, output, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { SidebarStateService } from '../../../services/sidebar-state.service';

interface QuickPrompt { icon: string; label: string; prompt: string; }
interface DietaryPref  { value: string; label: string; checked: boolean; }

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.scss'
})
export class SidebarComponent {
  promptSelected    = output<string>();
  preferencesChanged = output<string[]>();
  clearRequested    = output<void>();

  protected sidebarState = inject(SidebarStateService);

  quickPrompts: QuickPrompt[] = [
    { icon: '🌿', label: 'Use my ingredients',  prompt: 'I have spinach, chickpeas and coconut milk. What can I make?' },
    { icon: '📅', label: 'Weekly meal plan',    prompt: 'Create a healthy vegan meal plan for this week' },
    { icon: '🛒', label: 'Shopping list',       prompt: 'Generate a shopping list for 5 days of vegetarian lunches' },
    { icon: '⚡', label: 'Quick dinner',        prompt: 'Give me a quick 15-minute vegan dinner idea' },
    { icon: '💪', label: 'Nutrition info',      prompt: "What's the protein content in a black bean burrito bowl?" },
  ];

  preferences: DietaryPref[] = [
    { value: 'vegan',        label: 'Vegan',        checked: true  },
    { value: 'gluten-free',  label: 'Gluten-Free',  checked: false },
    { value: 'high-protein', label: 'High Protein', checked: false },
    { value: 'low-carb',     label: 'Low Carb',     checked: false },
    { value: 'quick-meals',  label: '< 30 min',     checked: false },
  ];

  selectPrompt(prompt: string): void {
    this.promptSelected.emit(prompt);
    this.sidebarState.close();
  }

  onPreferenceChange(): void {
    this.preferencesChanged.emit(
      this.preferences.filter(p => p.checked).map(p => p.value)
    );
  }
}
