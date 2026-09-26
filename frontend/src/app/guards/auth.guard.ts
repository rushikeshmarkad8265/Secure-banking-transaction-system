/*
 * Line 1: Route authentication guard preventing unauthenticated access to protected banking views.
 * Line 2: Checks active login session and token validity, redirecting unauthenticated users to login.
 * Line 3: Enforces customer session boundary across dashboard, transfer, and audit history routes.
 */

import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const authGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);

  if (auth.isLoggedIn()) {
    return true;
  }

  return router.createUrlTree(['/login']);
};
