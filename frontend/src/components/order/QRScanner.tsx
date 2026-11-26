// src/components/order/QRScanner.tsx
import { useRef, useState } from "react";
import { Scanner, useDevices, type IDetectedBarcode } from "@yudiel/react-qr-scanner";
import { Button } from "@/components/ui/Button";
import { apiClient, extractErrorMessage } from "@/api/client";
import { toast } from "sonner";
import type { Order } from "@/types/order";

type Props = { 
  orderId: string; 
  onSuccess: (updatedOrder: Order) => void;
  onCancel: () => void;
};

export function QRScanner({ orderId, onSuccess, onCancel }: Props) {
  const devices = useDevices();
  const [deviceId, setDeviceId] = useState<string | undefined>();
  const busy = useRef(false);
  const [error, setError] = useState<string>("");

  async function handleScan(codes: IDetectedBarcode[]) {
    if (busy.current || !codes.length) return;
    busy.current = true;

    try {
      const { data } = await apiClient.post(`/orders/${orderId}/confirm-delivery`, {
        token: codes[0].rawValue,
      });
      toast.success("Delivery confirmed via QR ✅");
      onSuccess(data);
    } catch (err) {
      const msg = extractErrorMessage(err);
      setError(msg);
      toast.error(msg);
    } finally {
      setTimeout(() => (busy.current = false), 3000); // 3s cooldown
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <select 
          value={deviceId} 
          onChange={(e) => setDeviceId(e.target.value)}
          className="text-sm p-2 border rounded dark:bg-zinc-800"
        >
          <option value="">Default Camera</option>
          {devices.map((d) => (
            <option key={d.deviceId} value={d.deviceId}>
              {d.label || `Camera ${d.deviceId.slice(0, 5)}`}
            </option>
          ))}
        </select>
        <Button variant="outline" size="sm" onClick={onCancel}>Cancel</Button>
      </div>

      <div className="rounded-xl overflow-hidden border-2 border-primary/20">
        <Scanner
          onScan={handleScan}
          onError={(e) => setError("Camera error: " + String(e))}
          formats={["qr_code"]}
          constraints={deviceId ? { deviceId } : { facingMode: "environment" }}
        />
      </div>
      
      {error && <p className="text-sm text-red-500 text-center">{error}</p>}
    </div>
  );
}