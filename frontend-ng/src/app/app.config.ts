import { ApplicationConfig, provideExperimentalZonelessChangeDetection, APP_INITIALIZER } from '@angular/core';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { provideHttpClient, withFetch, HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

import { routes } from './app.routes';

function warmupAgents(http: HttpClient): () => Promise<void> {
  return () => firstValueFrom(http.get('/api/health'), { defaultValue: null }).then(() => {});
}

export const appConfig: ApplicationConfig = {
  providers: [
    provideExperimentalZonelessChangeDetection(),
    provideRouter(routes, withComponentInputBinding()),
    provideHttpClient(withFetch()),
    {
      provide: APP_INITIALIZER,
      useFactory: warmupAgents,
      deps: [HttpClient],
      multi: true,
    },
  ],
};
