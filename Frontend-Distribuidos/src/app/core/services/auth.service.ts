// core/services/auth.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';

export interface LoginResponse {
  valido: boolean;
  id_usuario?: number;
  jwt?: string;
  token?: string;
}

export interface RegisterResponse {
  resultado: string;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private apiUrl = 'http://localhost:5000/auth';
  private jwtKey = 'auth_token';
  private userIdKey = 'user_id';

  constructor(private http: HttpClient) {}

  login(usuario: string, password: string): Observable<LoginResponse> {
    // Compatibilidad temporal: enviamos usuario y username.

    console.log(`Intentando login con usuario=${usuario}`); // Log para depuración
    const payload = { usuario, username: usuario, password };

    return this.http.post<LoginResponse>(`${this.apiUrl}/login`, payload).pipe(
      tap(response => {
        const jwt = response.jwt || response.token;
        console.log(`Login response for usuario=${usuario}:`, response); // Log para depuración
        
        if (response.valido && jwt && response.id_usuario !== undefined) {
          sessionStorage.setItem(this.jwtKey, jwt);
          sessionStorage.setItem(this.userIdKey, response.id_usuario.toString());
        }
      })
    );
  }

  register(username: string, email: string, password: string, id_rol: number = 1): Observable<RegisterResponse> {
    return this.http.post<RegisterResponse>(`${this.apiUrl}/register`, {
      username,
      email,
      password,
      id_rol
    });
  }

  logout(): Observable<RegisterResponse> {
    return this.http.post<RegisterResponse>(`${this.apiUrl}/logout`, {}).pipe(
      tap(() => {
        sessionStorage.removeItem(this.jwtKey);
        sessionStorage.removeItem(this.userIdKey);
      })
    );
  }

  getJwt(): string | null {
    return sessionStorage.getItem(this.jwtKey);
  }

  getToken(): string | null {
    // Alias para compatibilidad con el resto del frontend.
    return this.getJwt();
  }

  getCurrentUserId(): number | null {
    const id = sessionStorage.getItem(this.userIdKey);
    return id ? parseInt(id, 10) : null;
  }

  isAuthenticated(): boolean {
    return !!this.getJwt() && !!this.getCurrentUserId();
  }
}