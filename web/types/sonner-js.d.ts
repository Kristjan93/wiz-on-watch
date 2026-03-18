declare module "sonner-js" {
  interface ToastOptions {
    id?: string;
    description?: string;
    duration?: number;
    closeButton?: boolean;
    richColors?: boolean;
    position?: "top-left" | "top-center" | "top-right" | "bottom-left" | "bottom-center" | "bottom-right";
    invert?: boolean;
    onDismiss?: () => void;
    onAutoClose?: () => void;
    action?: { label: string; onClick: (e: MouseEvent) => void; cancel?: boolean };
  }

  interface ToastConfig {
    theme?: "light" | "dark";
    expand?: boolean;
    visibleToasts?: number;
    gap?: number;
    offset?: number;
    mobileOffset?: number;
    dir?: "ltr" | "rtl";
    toastOptions?: ToastOptions;
  }

  interface Toast {
    (title: string, options?: ToastOptions): string;
    message(title: string, options?: ToastOptions): string;
    success(title: string, options?: ToastOptions): string;
    error(title: string, options?: ToastOptions): string;
    info(title: string, options?: ToastOptions): string;
    warning(title: string, options?: ToastOptions): string;
    loading(title: string, options?: ToastOptions): string;
    dismiss(id?: string): void;
    promise<T>(promise: Promise<T> | (() => Promise<T>), options?: {
      loading?: string;
      success?: string | ((data: T) => string);
      error?: string | ((error: unknown) => string);
      description?: string | ((data: unknown) => string);
      finally?: () => void;
    }): void;
    config(options: ToastConfig): void;
  }

  const toast: Toast;
  export default toast;
}
