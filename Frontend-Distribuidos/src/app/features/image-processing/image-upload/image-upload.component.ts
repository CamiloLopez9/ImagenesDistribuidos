import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ImageService } from '../../../core/services/image.service';
import { AuthService } from '../../../core/services/auth.service';

interface ImageFile {
  file: File;
  preview: string;
  progress: number;
  isUploading: boolean;
  isCompleted: boolean;
  error?: string;
  ruta_http?: string;        // ✅ Nueva propiedad para la ruta sin espacios
  nombre_original?: string;  // ✅ Nueva propiedad para el nombre original
}

@Component({
  selector: 'app-image-upload',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './image-upload.component.html',
  styleUrls: ['./image-upload.component.scss']
})
export class ImageUploadComponent implements OnInit {
  images: ImageFile[] = [];
  isDragging = false;
  isUploading = false;
  allowedFormats = ['image/jpeg', 'image/jpg', 'image/png', 'image/tiff', 'image/tif'];
  maxFileSize = 10 * 1024 * 1024; // 10MB
  maxFiles = 50;

  constructor(
    private router: Router,
    private imageService: ImageService,
    private authService: AuthService
  ) {}

  ngOnInit() {}

  get totalSize(): number {
    return this.images.reduce((sum, img) => sum + img.file.size, 0);
  }

  onDragOver(event: DragEvent) {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = true;
  }

  onDragLeave(event: DragEvent) {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
  }

  onDrop(event: DragEvent) {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
    const files = Array.from(event.dataTransfer?.files || []);
    this.handleFiles(files);
  }

  onFileSelect(event: Event) {
    const input = event.target as HTMLInputElement;
    const files = Array.from(input.files || []);
    this.handleFiles(files);
  }

  handleFiles(files: File[]) {
    const validFiles = files.filter(file => this.validateFile(file));
    if (this.images.length + validFiles.length > this.maxFiles) {
      alert(`Máximo ${this.maxFiles} imágenes permitidas`);
      return;
    }
    validFiles.forEach(file => {
      const reader = new FileReader();
      reader.onload = (e) => {
        const imageFile: ImageFile = {
          file,
          preview: e.target?.result as string,
          progress: 0,
          isUploading: false,
          isCompleted: false
        };
        this.images.push(imageFile);
      };
      reader.readAsDataURL(file);
    });
  }

  validateFile(file: File): boolean {
    if (!this.allowedFormats.includes(file.type.toLowerCase())) {
      alert(`Formato no válido: ${file.name}. Solo se permiten JPG, PNG, TIF`);
      return false;
    }
    if (file.size > this.maxFileSize) {
      alert(`Archivo muy grande: ${file.name}. Máximo 10MB`);
      return false;
    }
    if (this.images.some(img => img.file.name === file.name && img.file.size === file.size)) {
      alert(`Archivo duplicado: ${file.name}`);
      return false;
    }
    return true;
  }

  removeImage(index: number) {
    if (!this.images[index].isUploading) {
      this.images.splice(index, 1);
    }
  }

  clearAllImages() {
    if (!this.isUploading) {
      this.images = [];
    }
  }

  // 🚀 Subida directa de imágenes (sin crear solicitud explícita)
  uploadAll() {
    if (this.images.length === 0) {
      alert('Selecciona al menos una imagen');
      return;
    }

    // Verificar autenticación
    const token = localStorage.getItem('auth_token') || sessionStorage.getItem('auth_token');
    if (!token) {
      alert('Sesión expirada. Por favor, inicia sesión nuevamente.');
      return;
    }

    this.isUploading = true;

    this.images.forEach(image => {
      image.isUploading = true;
      image.progress = 0;

      this.imageService.uploadImage(image.file).subscribe({
        next: (response: any) => {
          console.log('Imagen subida exitosamente:', response);
          image.progress = 100;
          image.isUploading = false;
          image.isCompleted = true;
          
          // ✅ GUARDAR LA RUTA_HTTP Y NOMBRE ORIGINAL
          image.ruta_http = response.ruta_http;
          image.nombre_original = response.nombre_original || image.file.name;
        },
        error: (err: any) => {
          console.error('Error al subir imagen:', err);
          image.error = 'Error en el upload';
          image.isUploading = false;
          this.isUploading = false;
        },
        complete: () => {
          if (this.images.every(img => img.isCompleted || img.error)) {
            this.isUploading = false;
            setTimeout(() => this.proceedToConfiguration(), 1000);
          }
        }
      });
    });
  }

  retryUpload(image: ImageFile) {
    image.error = undefined;
    image.progress = 0;
    image.isUploading = true;
    image.isCompleted = false;

    this.imageService.uploadImage(image.file).subscribe({
      next: (response: any) => {
        console.log('Reintento exitoso:', response);
        image.progress = 100;
        image.isUploading = false;
        image.isCompleted = true;
        
        // ✅ GUARDAR LA RUTA_HTTP Y NOMBRE ORIGINAL
        image.ruta_http = response.ruta_http;
        image.nombre_original = response.nombre_original || image.file.name;
      },
      error: (err: any) => {
        console.error('Error al reintentar:', err);
        image.error = 'Error en el upload';
        image.isUploading = false;
      }
    });
  }

  proceedToConfiguration() {
    const completedImages = this.images.filter(img => img.isCompleted);
    if (completedImages.length > 0) {
      sessionStorage.setItem('uploadedImages', JSON.stringify(
        completedImages.map(img => ({
          name: img.nombre_original || img.file.name,
          size: img.file.size,
          type: img.file.type,
          preview: img.preview,
          ruta_http: img.ruta_http  // ✅ Guardar ruta_http para procesamiento
        }))
      ));
      this.router.navigate(['/image-processing/transformation-config']);
    }
  }

  getProgressColor(progress: number): string {
    if (progress < 30) return '#f44336';
    if (progress < 70) return '#ff9800';
    return '#4caf50';
  }

  getFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }
}