"use client";

import PhotoFrame from "./PhotoFrame";
import { photos } from "@/lib/config";

// Foto di surat disusun vertikal agar nyaman dibaca di smartphone.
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
