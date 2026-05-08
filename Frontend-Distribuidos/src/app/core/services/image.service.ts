// src/app/core/services/image.service.ts

import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError, timer, of } from 'rxjs'; // Añadimos 'of'
import { catchError, switchMap, map, timeout, filter, take } from 'rxjs/operators';

export interface ProcessingResult {
  id_solicitud: number;
  resultados: Array<{
    imagen: string;
    ruta: string;
    formato: string;
  }>;
}

export interface LoteResponse {
  status: 'accepted' | 'completed' | 'error' | 'pending';
  lote_id?: string;
  data?: ProcessingResult;
  error?: string;
  message?: string;
}

@Injectable({
  providedIn: 'root'
})
export class ImageService {
  private backendUrl = 'http://localhost:5000';

  constructor(private http: HttpClient) {}

  uploadImage(file: File): Observable<any> {
    const token = localStorage.getItem('auth_token') || sessionStorage.getItem('auth_token');
    if (!token) {
      return throwError(() => new Error('Token no disponible'));
    }

    const formData = new FormData();
    formData.append('file', file);

    return this.http.post(
      `${this.backendUrl}/imagenes/subir`,
      formData,
      {
        headers: { 'Authorization': `Bearer ${token}` }
      }
    ).pipe(
      timeout(30000),
      catchError(this.handleError)
    );
  }

  procesarLote(lote: any[]): Observable<ProcessingResult> {
    const token = localStorage.getItem('auth_token') || sessionStorage.getItem('auth_token');
    if (!token) {
      return throwError(() => new Error('Token no disponible'));
    }

    return this.http.post<LoteResponse>(
      `${this.backendUrl}/procesar-lote`,
      lote,
      {
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      }
    ).pipe(
      catchError(this.handleError),
      switchMap(response => {
        if (response.status !== 'accepted' || !response.lote_id) {
          throw new Error('No se pudo iniciar el procesamiento');
        }

        const loteId = response.lote_id;
        console.log('✅ Lote iniciado con ID:', loteId);

        // Función de polling refactorizada
        const pollForResults = (): Observable<ProcessingResult> => {
          return timer(0, 2000).pipe(
            switchMap(() => this.http.get<LoteResponse>(`${this.backendUrl}/procesar-lote/${loteId}`)),
            map(result => {
              console.log('📊 Estado del lote:', result);
              if (result.status === 'completed' && result.data) {
                return result.data; // Devolvemos directamente los datos
              } else if (result.status === 'error') {
                throw new Error(result.error || 'Error en el procesamiento');
              } else {
                // Si es 'pending', retornamos null para continuar el flujo sin errores.
                return null;
              }
            }),
            // Filtramos los valores nulos (que representan 'pending')
            filter(result => result !== null),
            // Tomamos solo el primer resultado válido (cuando el estado sea 'completed')
            take(1)
          );
        };

        return pollForResults();
      })
    );
  }

  private handleError(error: HttpErrorResponse) {
    let errorMsg = 'Error desconocido';
    if (error.error instanceof ErrorEvent) {
      errorMsg = `Error del cliente: ${error.error.message}`;
    } else {
      errorMsg = `Código ${error.status}: ${error.message}`;
    }
    return throwError(() => new Error(errorMsg));
  }
}