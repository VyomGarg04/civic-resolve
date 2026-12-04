"use client";

import dynamic from "next/dynamic";
import type { MapMarker } from "@/lib/types";

const ComplaintMapInner = dynamic(() => import("./ComplaintMapInner"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[360px] rounded-lg border border-slate-200 bg-slate-100 flex items-center justify-center text-sm text-slate-500">
      Loading interactive map...
    </div>
  ),
});

export interface ComplaintMapProps {
  markers?: MapMarker[];
  center?: [number, number];
  zoom?: number;
  height?: string;
  selectable?: boolean;
  selectedPosition?: [number, number] | null;
  onSelectPosition?: (lat: number, lng: number) => void;
}

export function ComplaintMap(props: ComplaintMapProps) {
  return <ComplaintMapInner {...props} />;
}
