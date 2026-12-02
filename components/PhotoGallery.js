"use client";

import PhotoFrame from "./PhotoFrame";
import { photos } from "@/lib/config";

// Galeri foto di bagian bawah surat.
export default function PhotoGallery({ items = photos.letterGallery }) {
  return (
    <div className="photo-peek">
      {items.map((photo, index) => (
        <PhotoFrame
          key={`${photo.src}-${index}`}
          photo={photo}
          index={index}
          maxWidth={300}
          className="mx-auto"
        />
      ))}
    </div>
  );
}