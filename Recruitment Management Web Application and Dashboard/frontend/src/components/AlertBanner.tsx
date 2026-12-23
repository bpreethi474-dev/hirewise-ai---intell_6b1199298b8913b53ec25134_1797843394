import React from "react";
import { AlertCircle, CheckCircle2, Info, ShieldAlert } from "lucide-react";

interface AlertBannerProps {
  variant?: "error" | "warning" | "info" | "success" | "review";
  title?: string;
  message: string;
  details?: string[];
  onDismiss?: () => void;
}

const STYLES = {
  error: {
    box: "border-red-200 bg-red-50 text-red-900",
    icon: <AlertCircle className="h-5 w-5 text-red-600 shrink-0 mt-0.5" />,
  },
  warning: {
    box: "border-amber-200 bg-amber-50 text-amber-900",
    icon: <AlertCircle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />,
  },
  info: {
    box: "border-indigo-200 bg-indigo-50 text-indigo-900",
    icon: <Info className="h-5 w-5 text-indigo-600 shrink-0 mt-0.5" />,
  },
  success: {
    box: "border-emerald-200 bg-emerald-50 text-emerald-900",
    icon: <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" />,
  },
  review: {
    box: "border-sky-200 bg-sky-50 text-sky-900",
    icon: <ShieldAlert className="h-5 w-5 text-sky-600 shrink-0 mt-0.5" />,
  },
};

export const AlertBanner: React.FC<AlertBannerProps> = ({
  variant = "info",
  title,
  message,
  details,
  onDismiss,
}) => {
  const style = STYLES[variant];
  return (
    <div className={`flex items-start gap-3 rounded-xl border p-4 text-sm ${style.box}`}>
      {style.icon}
      <div className="flex-1 min-w-0">
        {title && <p className="font-semibold mb-0.5">{title}</p>}
        <p className="break-words">{message}</p>
        {details && details.length > 0 && (
          <ul className="mt-1.5 list-disc list-inside text-xs opacity-90 space-y-0.5">
            {details.map((d, idx) => (
              <li key={idx}>{d}</li>
            ))}
          </ul>
        )}
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-medium underline opacity-75 hover:opacity-100 shrink-0"
        >
          Dismiss
        </button>
      )}
    </div>
  );
};
