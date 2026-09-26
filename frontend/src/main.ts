/*
 * Line 1: Main TypeScript entrypoint that bootstraps the Angular root component.
 * Line 2: Imports bootstrapApplication with provideHttpClient and provideRouter configurations.
 * Line 3: Initializes the client-side execution lifecycle for the digital banking portal.
 */

import { bootstrapApplication } from '@angular/platform-browser';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { AppComponent } from './app/app.component';
import { routes } from './app/app.routes';

bootstrapApplication(AppComponent, {
  providers: [
    provideHttpClient(withFetch()),
    provideRouter(routes)
  ]
}).catch(err => console.error(err));
