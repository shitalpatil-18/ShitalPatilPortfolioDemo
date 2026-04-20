import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () =>
      import('./components/chat/chat.component').then(m => m.ChatComponent),
  },
  {
    path: 'architecture',
    loadComponent: () =>
      import('./components/architecture/architecture.component').then(m => m.ArchitectureComponent),
  },
  {
    path: 'contact',
    loadComponent: () =>
      import('./components/contact/contact.component').then(m => m.ContactComponent),
  },
  { path: '**', redirectTo: '' },
];
