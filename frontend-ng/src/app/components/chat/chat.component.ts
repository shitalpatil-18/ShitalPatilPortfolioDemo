import {
  Component, signal, inject, ViewChild,
  ElementRef, AfterViewChecked
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { ChatService } from '../../services/chat.service';
import { SessionService } from '../../services/session.service';
import { SidebarStateService } from '../../services/sidebar-state.service';
import { Message, Recipe } from '../../models';
import { SidebarComponent } from './sidebar/sidebar.component';
import { RecipePanelComponent } from './recipe-panel/recipe-panel.component';
import { RecipeCardComponent } from './recipe-card/recipe-card.component';
import { NutritionBlockComponent } from './nutrition-block/nutrition-block.component';
import { MealPlanGridComponent } from './meal-plan-grid/meal-plan-grid.component';
import { ShoppingListComponent } from './shopping-list/shopping-list.component';

const WELCOME: Message = {
  role: 'assistant',
  text: "👋 Hi! I'm your Smart Recipe Assistant powered by multiple AI agents.\n\nTell me what ingredients you have, ask for a meal plan, or request a shopping list. I'll coordinate my team of specialized agents to help you eat healthier! 🌱",
};

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [
    RouterLink, FormsModule,
    SidebarComponent, RecipePanelComponent,
    RecipeCardComponent, NutritionBlockComponent,
    MealPlanGridComponent, ShoppingListComponent,
  ],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.scss'
})
export class ChatComponent implements AfterViewChecked {
  @ViewChild('msgContainer') private msgContainer!: ElementRef<HTMLElement>;
  @ViewChild('msgInput')     private msgInput!: ElementRef<HTMLTextAreaElement>;

  private chat    = inject(ChatService);
  private session = inject(SessionService);
  protected sb    = inject(SidebarStateService);

  messages     = signal<Message[]>([WELCOME]);
  isLoading    = signal(false);
  loadingLabel = signal('Supervisor routing...');
  panelRecipe  = signal<Recipe | null>(null);

  inputText    = '';
  preferences  = ['vegan'];

  private scrollPending = false;

  get canSend(): boolean {
    return this.inputText.trim().length > 0 && !this.isLoading();
  }

  ngAfterViewChecked(): void {
    if (this.scrollPending) {
      const el = this.msgContainer?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
      this.scrollPending = false;
    }
  }

  onKeydown(e: KeyboardEvent): void {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      this.send();
    }
  }

  onInput(e: Event): void {
    const el = e.target as HTMLTextAreaElement;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
  }

  send(): void {
    const raw = this.inputText.trim();
    if (!raw || this.isLoading()) return;
    const message = raw.slice(0, 1000).replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
    if (!message) return;

    this.inputText = '';
    this.resetInputHeight();
    this.pushMessage({ role: 'user', text: message });
    this.isLoading.set(true);
    this.loadingLabel.set('Supervisor routing request...');

    this.chat.sendMessage({ sessionId: this.session.getId(), message, preferences: this.preferences })
      .subscribe({
        next: (res) => {
          this.pushMessage({ role: 'assistant', text: res.reply || '', response: res });
          this.isLoading.set(false);
        },
        error: () => {
          this.pushMessage({ role: 'assistant', text: 'Sorry, something went wrong. Please try again.' });
          this.isLoading.set(false);
        },
      });
  }

  clear(): void {
    this.chat.clearSession(this.session.getId()).subscribe();
    this.session.reset();
    this.messages.set([{ role: 'assistant', text: '🌱 Conversation cleared. What would you like to cook today?' }]);
    this.scrollPending = true;
  }

  onPromptSelected(prompt: string): void {
    this.inputText = prompt;
    setTimeout(() => this.msgInput?.nativeElement.focus());
  }

  onPreferencesChanged(prefs: string[]): void {
    this.preferences = prefs;
  }

  onAskNutrition(recipeName: string): void {
    this.inputText = `What is the nutritional breakdown for ${recipeName}?`;
    this.panelRecipe.set(null);
    setTimeout(() => this.msgInput?.nativeElement.focus());
  }

  private pushMessage(msg: Message): void {
    this.messages.update(list => [...list, msg]);
    this.scrollPending = true;
  }

  private resetInputHeight(): void {
    const el = this.msgInput?.nativeElement;
    if (el) { el.style.height = 'auto'; }
  }
}
