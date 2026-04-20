import { Component, input } from '@angular/core';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-shopping-list',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './shopping-list.component.html',
  styleUrl: './shopping-list.component.scss'
})
export class ShoppingListComponent {
  items = input.required<string[]>();
  checked: boolean[] = [];

  ngOnInit(): void {
    this.checked = this.items().map(() => false);
  }
}
