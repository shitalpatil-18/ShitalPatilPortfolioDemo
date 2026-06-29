export interface Recipe {
  name: string;
  time?: number | string;   // backend field from recipe_agent.py
  prepTime?: string;
  cookTime?: string;
  totalTime?: string;
  servings?: number;
  calories?: number;
  ingredients: string[];
  steps: string[];
}

export interface Nutrition {
  calories?: number | string;
  protein?: number | string;
  carbs?: number | string;
  fat?: number | string;
  [key: string]: number | string | undefined;
}

export interface MealPlan {
  [day: string]: {
    breakfast?: string;
    lunch?: string;
    dinner?: string;
    snack?: string;
    [meal: string]: string | undefined;
  };
}

export type MessageIntent =
  | 'recipe'
  | 'meal_plan'
  | 'nutrition'
  | 'shopping_list'
  | 'general';

export interface ChatResponse {
  reply: string;
  intent: MessageIntent;
  recipes?: Recipe[];
  nutrition?: Nutrition;
  mealPlan?: MealPlan;
  shoppingList?: string[];
}

export interface Message {
  role: 'user' | 'assistant';
  text: string;
  response?: ChatResponse;
}
