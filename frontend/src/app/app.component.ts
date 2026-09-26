/*
 * Line 1: Root application component controlling main layout and global navigation bar.
 * Line 2: Tracks user authentication status and provides logout and route outlet binding.
 * Line 3: Serves as the top-level shell for the digital banking web portal.
 */

import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, Router, NavigationEnd } from '@angular/router';
import { AuthService } from './services/auth.service';
import { filter } from 'rxjs/operators';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent {
  auth = inject(AuthService);
  private router = inject(Router);
  currentUrl = '/login';

  constructor() {
    this.router.events
      .pipe(filter((event): event is NavigationEnd => event instanceof NavigationEnd))
      .subscribe((event: NavigationEnd) => {
        this.currentUrl = event.urlAfterRedirects || event.url;
      });
  }

  get showNavLinks(): boolean {
    return this.auth.isLoggedIn() && !this.currentUrl.includes('/login');
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
