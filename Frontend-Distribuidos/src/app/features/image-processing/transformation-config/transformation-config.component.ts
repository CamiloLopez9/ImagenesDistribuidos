// src/app/features/image-processing/transformation-config/transformation-config.component.ts
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormArray, FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { ImageService, ProcessingResult } from '../../../core/services/image.service';

interface UploadedImage {
  name: string;
  size: number;
  type: string;
  preview: string;
  ruta_http: string;
}

@Component({
  selector: 'app-transformation-config',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './transformation-config.component.html',
  styleUrls: ['./transformation-config.component.scss']
})
export class TransformationConfigComponent implements OnInit {
  images: UploadedImage[] = [];
  configForm!: FormGroup;
  expandedPanels: boolean[] = [];
  isProcessing = false;

  rotationOptions = [
    { value: 0, label: '0°' },
    { value: 90, label: '90°' },
    { value: 180, label: '180°' },
    { value: 270, label: '270°' }
  ];

  flipOptions = [
    { value: 'horizontal', label: 'Horizontal' },
    { value: 'vertical', label: 'Vertical' }
  ];

  formatOptions = [
    { value: 'jpeg', label: 'JPG' },
    { value: 'png', label: 'PNG' },
    { value: 'tiff', label: 'TIF' }
  ];

  positionOptions = [
    { value: 'top-left', label: 'Superior izquierda' },
    { value: 'top-right', label: 'Superior derecha' },
    { value: 'bottom-left', label: 'Inferior izquierda' },
    { value: 'bottom-right', label: 'Inferior derecha' },
    { value: 'center', label: 'Centro' }
  ];

  constructor(
    private fb: FormBuilder, 
    private router: Router,
    private imageService: ImageService
  ) {}

  ngOnInit() {
    this.loadImages();
    this.initializeForm();
  }

  loadImages() {
    const savedImages = sessionStorage.getItem('uploadedImages');

    if (savedImages) {
      this.images = JSON.parse(savedImages);
    } else {
      this.images = [
        { 
          name: 'demo1.jpg', 
          size: 150000, 
          type: 'image/jpeg', 
          preview: 'https://via.placeholder.com/150',
          ruta_http: 'http://localhost:5003/imagenes/demo1.jpg' 
        },
        { 
          name: 'demo2.png', 
          size: 200000, 
          type: 'image/png', 
          preview: 'https://via.placeholder.com/150',
          ruta_http: 'http://localhost:5003/imagenes/demo2.png' 
        }
      ];
      sessionStorage.setItem('uploadedImages', JSON.stringify(this.images));
    }

    this.expandedPanels = new Array(this.images.length).fill(false);
  }

  initializeForm() {
    this.configForm = this.fb.group({
      images: this.fb.array([])
    });

    this.images.forEach(() => this.addImageConfig());
  }

  get imagesFormArray(): FormArray {
    return this.configForm.get('images') as FormArray;
  }

  addImageConfig() {
    const imageConfig = this.fb.group({
      grayscale: [false],
      resizeEnabled: [false],
      resizeWidth: [800, [Validators.min(1), Validators.max(4000)]],
      resizeHeight: [600, [Validators.min(1), Validators.max(4000)]],
      maintainAspectRatio: [true],
      cropEnabled: [false],
      cropX: [0, [Validators.min(0)]],
      cropY: [0, [Validators.min(0)]],
      cropWidth: [100, [Validators.min(1)]],
      cropHeight: [100, [Validators.min(1)]],
      rotateEnabled: [false],
      rotateDegrees: [0],
      flipEnabled: [false],
      flipDirection: ['horizontal'],
      blurEnabled: [false],
      blurIntensity: [5, [Validators.min(1), Validators.max(10)]],
      sharpenEnabled: [false],
      sharpenIntensity: [5, [Validators.min(1), Validators.max(10)]],
      brightnessEnabled: [false],
      brightnessValue: [0, [Validators.min(-100), Validators.max(100)]],
      contrastEnabled: [false],
      contrastValue: [0, [Validators.min(-100), Validators.max(100)]],
      watermarkEnabled: [false],
      watermarkText: ['', [Validators.maxLength(50)]],
      watermarkPosition: ['bottom-right'],
      watermarkOpacity: [70, [Validators.min(10), Validators.max(100)]],
      formatEnabled: [false],
      formatType: ['jpeg'],
      formatQuality: [85, [Validators.min(10), Validators.max(100)]]
    });

    this.imagesFormArray.push(imageConfig);
  }

  togglePanel(index: number) {
    this.expandedPanels[index] = !this.expandedPanels[index];
  }

  getImageConfig(index: number): FormGroup {
    return this.imagesFormArray.at(index) as FormGroup;
  }

  hasTransformations(index: number): boolean {
    const config = this.getImageConfig(index).value;
    return config.grayscale ||
      config.resizeEnabled ||
      config.cropEnabled ||
      config.rotateEnabled ||
      config.flipEnabled ||
      config.blurEnabled ||
      config.sharpenEnabled ||
      config.brightnessEnabled ||
      config.contrastEnabled ||
      config.watermarkEnabled ||
      config.formatEnabled;
  }

  getTransformationCount(index: number): number {
    const config = this.getImageConfig(index).value;
    let count = 0;
    Object.keys(config).forEach(key => { if (config[key]) count++; });
    return count;
  }

  applyToAll() {
    if (this.imagesFormArray.length > 0) {
      const firstImageConfig = this.getImageConfig(0).value;
      for (let i = 1; i < this.imagesFormArray.length; i++) {
        this.getImageConfig(i).patchValue(firstImageConfig);
      }
    }
  }

  resetConfig(index: number) {
    this.getImageConfig(index).reset();
  }

  resetAllConfigs() {
    this.imagesFormArray.controls.forEach(control => control.reset());
  }

  isFormValid(): boolean {
    return this.configForm.valid &&
      this.imagesFormArray.controls.some((_, index) => this.hasTransformations(index));
  }

  // src/app/features/image-processing/transformation-config/transformation-config.component.ts
// src/app/features/image-processing/transformation-config/transformation-config.component.ts
startProcessing() {
  if (!this.isFormValid()) {
    alert('Por favor, configura al menos una transformación para alguna imagen');
    return;
  }

  this.isProcessing = true;

  const lote = this.images.map((image, index) => {
    const config = this.getImageConfig(index).value;
    const transformaciones: any[] = [];

    if (config.grayscale) {
      transformaciones.push({ nombre: "grises", parametros: {} });
    }
    if (config.resizeEnabled) {
      transformaciones.push({ 
        nombre: "redimensionar", 
        parametros: { 
          ancho: config.resizeWidth, 
          alto: config.resizeHeight 
        } 
      });
    }
    if (config.rotateEnabled) {
      transformaciones.push({ 
        nombre: "rotar", 
        parametros: { angulo: config.rotateDegrees } 
      });
    }
    if (config.flipEnabled) {
      transformaciones.push({ 
        nombre: "reflejar", 
        parametros: { horizontal: config.flipDirection === 'horizontal' } 
      });
    }
    if (config.blurEnabled) {
      transformaciones.push({ 
        nombre: "desenfocar", 
        parametros: { radio: config.blurIntensity } 
      });
    }
    if (config.sharpenEnabled) {
      transformaciones.push({ nombre: "perfilar", parametros: {} });
    }

    return {
      nombre: image.name,
      ruta: image.ruta_http,
      transformaciones: transformaciones
    };
  });

  this.imageService.procesarLote(lote).subscribe({
    next: (resultado: ProcessingResult) => {
      console.log('✅ Procesamiento completado:', resultado);
      
      try {
        sessionStorage.setItem('processingResults', JSON.stringify(resultado));
        console.log('✅ Resultados guardados correctamente');
      } catch (e) {
        console.error('❌ Error al guardar resultados:', e);
        alert('Error al guardar los resultados. Por favor, inténtalo de nuevo.');
        return;
      }

      this.isProcessing = false;
      this.router.navigate(['/image-processing/results']);
    },
    error: (error) => {
      console.error('❌ ERROR EN PROCESAMIENTO:', error);
      this.isProcessing = false;
      
      // ✅ Eliminar la verificación de PendingError (ya se maneja en el servicio)
      // Solo mostrar alert si es un error real
      if (error.message && error.message !== 'pending') {
        alert(`Error al procesar las imágenes: ${error.message}`);
      }
    }
  });
}

  goBack() {
    this.router.navigate(['/image-processing/upload']);
  }

  getFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  validateWatermark(index: number): boolean {
    const config = this.getImageConfig(index);
    const watermarkEnabled = config.get('watermarkEnabled')?.value;
    const watermarkText = config.get('watermarkText')?.value;
    return !watermarkEnabled || (watermarkEnabled && watermarkText && watermarkText.trim().length > 0);
  }

  getValidationErrors(index: number): string[] {
    const errors: string[] = [];
    const config = this.getImageConfig(index);
    if (config.get('watermarkEnabled')?.value && !config.get('watermarkText')?.value?.trim()) {
      errors.push('El texto de la marca de agua es requerido');
    }
    if (config.get('resizeEnabled')?.value) {
      const width = config.get('resizeWidth')?.value;
      const height = config.get('resizeHeight')?.value;
      if (width <= 0 || width > 4000) errors.push('El ancho debe estar entre 1 y 4000 píxeles');
      if (height <= 0 || height > 4000) errors.push('La altura debe estar entre 1 y 4000 píxeles');
    }
    return errors;
  }
}