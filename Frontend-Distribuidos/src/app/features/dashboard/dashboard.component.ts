// src/app/features/dashboard/dashboard.component.ts
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ImageUploadComponent } from '../image-processing/image-upload/image-upload.component';
import { TransformationConfigComponent } from '../image-processing/transformation-config/transformation-config.component';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

interface ProcessingResult {
  id_solicitud: number;
  resultados: Array<{
    imagen: string;
    ruta: string;
    formato: string;
  }>;
}

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, ImageUploadComponent, TransformationConfigComponent],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss']
})
export class DashboardComponent implements OnInit {
  processingResults: ProcessingResult | null = null;
  showResults = false;

  constructor(private authService: AuthService, private router: Router, private toast: ToastService) {}

  ngOnInit() {
    // Cargar resultados si existen
    const results = sessionStorage.getItem('processingResults');
    if (results) {
      try {
        this.processingResults = JSON.parse(results);
        this.showResults = true;
        
        // Actualizar estadísticas (solo si processingResults no es null)
        if (this.processingResults) {
          this.userStats.totalProcesadas += this.processingResults.resultados.length;
          this.userStats.ultimasActividades.unshift({
            fecha: new Date().toISOString().split('T')[0],
            descripcion: `Procesamiento completado: ${this.processingResults.resultados.length} imágenes`
          });
        }
      } catch (e) {
        console.error('Error parsing processing results:', e);
        sessionStorage.removeItem('processingResults');
      }
    }
  }

  userStats = {
    totalProcesadas: 0,
    activos: 0,
    ultimasActividades: [
      { fecha: '2025-09-20', descripcion: 'Imagen “lote_01.jpg” procesada' },
      { fecha: '2025-09-18', descripcion: 'Descargaste reporte de resultados' },
      { fecha: '2025-09-15', descripcion: 'Nuevo procesamiento iniciado' }
    ],
    nodosActivos: 3
  };

  scrollTo(sectionId: string): void {
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth' });
  }

  irNuevoProcesamiento() {
    // Limpiar resultados anteriores
    sessionStorage.removeItem('processingResults');
    this.showResults = false;
    this.processingResults = null;
    // Scroll to upload section
    document.getElementById('image-upload')?.scrollIntoView({ behavior: 'smooth' });
  }

  irHistorial() {
    console.log('Ir a Historial');
    // Aquí podrías implementar un historial real
  }

  irDescargas() {
    if (this.processingResults) {
      this.showResults = true;
      document.getElementById('results-section')?.scrollIntoView({ behavior: 'smooth' });
    } else {
      this.toast.warning('No hay resultados para descargar.');
    }
  }

  // ✅ Método seguro para descargar
  downloadImage(ruta: string, nombre: string) {
    const link = document.createElement('a');
    link.href = ruta;
    link.download = nombre;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  logout(): void {
    this.authService.logout().subscribe({
      next: () => {
        sessionStorage.removeItem('processingResults');
        this.toast.info('Sesión cerrada correctamente.');
        this.router.navigate(['/login']);
      },
      error: () => {
        this.router.navigate(['/login']);
      }
    });
  }
}