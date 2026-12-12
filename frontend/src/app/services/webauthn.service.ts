/*
 * File: frontend/src/app/services/webauthn.service.ts
 * Purpose: Bridges Angular frontend to W3C WebAuthn API for Windows Hello physical verification.
 * Description: Encodes and decodes base64url buffers, invokes native Windows biometric prompts.
 */

import { Injectable, inject } from '@angular/core';
import { ApiService } from './api.service';
import { firstValueFrom } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class WebAuthnService {
  private api = inject(ApiService);

  /** Checks if the current browser environment supports WebAuthn */
  isWebAuthnSupported(): boolean {
    return typeof window !== 'undefined' && !!window.PublicKeyCredential && !!navigator.credentials;
  }

  /** Checks if a platform authenticator (like Windows Hello or Touch ID) is available */
  async isPlatformAuthenticatorAvailable(): Promise<boolean> {
    if (!this.isWebAuthnSupported()) return false;
    try {
      return await window.PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable();
    } catch {
      return false;
    }
  }

  /** Converts a base64url string to ArrayBuffer */
  base64urlToBuffer(base64url: string): ArrayBuffer {
    const padding = '='.repeat((4 - (base64url.length % 4)) % 4);
    const base64 = (base64url + padding).replace(/-/g, '+').replace(/_/g, '/');
    const raw = window.atob(base64);
    const buffer = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) {
      buffer[i] = raw.charCodeAt(i);
    }
    return buffer.buffer;
  }

  /** Converts an ArrayBuffer to a URL-safe base64 string */
  bufferToBase64url(buffer: ArrayBuffer): string {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.length; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return window.btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
  }

  /** Enrolls Windows Hello for the current authenticated user */
  async registerWindowsHello(): Promise<any> {
    if (!this.isWebAuthnSupported()) {
      throw new Error("WebAuthn is not supported by this browser. Please use Chrome, Edge, or Brave.");
    }

    // 1. Fetch registration challenge options from backend
    const options: any = await firstValueFrom(this.api.getWebAuthnRegOptions());

    // 2. Prepare publicKey creation options
    const publicKeyOptions: PublicKeyCredentialCreationOptions = {
      challenge: this.base64urlToBuffer(options.challenge),
      rp: {
        name: options.rp.name,
        id: options.rp.id || window.location.hostname
      },
      user: {
        id: this.base64urlToBuffer(options.user.id),
        name: options.user.name,
        displayName: options.user.displayName
      },
      pubKeyCredParams: options.pubKeyCredParams || [
        { type: "public-key", alg: -7 },   // ES256
        { type: "public-key", alg: -257 }  // RS256
      ],
      timeout: options.timeout || 60000,
      authenticatorSelection: options.authenticatorSelection || {
        authenticatorAttachment: "platform",
        userVerification: "required",
        residentKey: "preferred"
      },
      attestation: options.attestation || "none"
    };

    // 3. Trigger native Windows Hello prompt
    const credential = await navigator.credentials.create({
      publicKey: publicKeyOptions
    }) as any;

    if (!credential) {
      throw new Error("Windows Hello registration was cancelled or timed out.");
    }

    // 4. Serialize credential for backend verification
    const credentialPayload = {
      id: credential.id,
      rawId: this.bufferToBase64url(credential.rawId),
      type: credential.type,
      response: {
        clientDataJSON: this.bufferToBase64url(credential.response.clientDataJSON),
        attestationObject: this.bufferToBase64url(credential.response.attestationObject)
      }
    };

    // 5. Send to Flask to store public key
    return await firstValueFrom(this.api.verifyWebAuthnReg(credentialPayload));
  }

  /** Authenticates a transaction with Windows Hello and returns verification result */
  async authenticateWindowsHello(transferToken: string): Promise<any> {
    if (!this.isWebAuthnSupported()) {
      throw new Error("WebAuthn is not supported by this browser.");
    }

    // 1. Fetch authentication options
    let options: any;
    try {
      options = await firstValueFrom(this.api.getWebAuthnAuthOptions());
    } catch (err: any) {
      if (err.status === 404 || err.error?.not_enrolled) {
        // Automatically auto-register Windows Hello if not yet enrolled
        await this.registerWindowsHello();
        options = await firstValueFrom(this.api.getWebAuthnAuthOptions());
      } else {
        throw err;
      }
    }

    // 2. Prepare allowCredentials
    const allowCredentials = (options.allowCredentials || []).map((cred: any) => ({
      id: this.base64urlToBuffer(cred.id),
      type: cred.type || 'public-key'
    }));

    const publicKeyOptions: PublicKeyCredentialRequestOptions = {
      challenge: this.base64urlToBuffer(options.challenge),
      timeout: options.timeout || 60000,
      rpId: options.rpId || window.location.hostname,
      allowCredentials: allowCredentials.length > 0 ? allowCredentials : undefined,
      userVerification: options.userVerification || 'required'
    };

    // 3. Trigger native Windows Hello dialog (Fingerprint / PIN / Face)
    const assertion = await navigator.credentials.get({
      publicKey: publicKeyOptions
    }) as any;

    if (!assertion) {
      throw new Error("Windows Hello verification was cancelled or timed out.");
    }

    // 4. Format assertion for backend
    const assertionPayload = {
      id: assertion.id,
      rawId: this.bufferToBase64url(assertion.rawId),
      type: assertion.type,
      response: {
        clientDataJSON: this.bufferToBase64url(assertion.response.clientDataJSON),
        authenticatorData: this.bufferToBase64url(assertion.response.authenticatorData),
        signature: this.bufferToBase64url(assertion.response.signature),
        userHandle: assertion.response.userHandle ? this.bufferToBase64url(assertion.response.userHandle) : null
      }
    };

    // 5. Submit to backend to verify signature and commit funds transfer
    return await firstValueFrom(this.api.verifyWebAuthnTransfer({
      transfer_token: transferToken,
      credential: assertionPayload
    }));
  }
}
