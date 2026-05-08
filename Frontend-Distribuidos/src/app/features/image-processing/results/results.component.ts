// src/app/features/image-processing/results/results.component.ts
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';

interface ProcessingResult {
  id_solicitud: number;
  resultados: Array<{
    imagen: string;
    ruta: string;
    formato: string;
  }>;
}

@Component({
  selector: 'app-results',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './results.component.html',
  styleUrls: ['./results.component.scss']
})
export class ResultsComponent implements OnInit {
  processingResults: ProcessingResult | null = null;
  isLoading = true;

  constructor(private router: Router) {}

  ngOnInit() {
    const results = sessionStorage.getItem('processingResults');
    if (results) {
      try {
        this.processingResults = JSON.parse(results);
      } catch (e) {
        console.error('Error al parsear resultados:', e);
        this.processingResults = null;
      }
    }
    this.isLoading = false;
  }

  downloadImage(ruta: string, nombre: string) {
    const link = document.createElement('a');
    link.href = ruta;
    link.download = nombre;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  goBack() {
    this.router.navigate(['/image-processing/upload']);
  }

  goToDashboard() {
    this.router.navigate(['/dashboard']);
  }
}