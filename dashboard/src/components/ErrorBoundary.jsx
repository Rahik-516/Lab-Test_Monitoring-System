/**
 * Top-level error boundary so a render error never blanks the proctor's screen
 * mid-exam. Shows a recoverable fallback instead of an empty window.
 */
import React from "react";

class ErrorBoundary extends React.Component {
    /**
     * @param {object} props - Component props.
     */
    constructor(props) {
        super(props);
        this.state = { hasError: false, message: "" };
    }

    /**
     * Derive error state from a thrown error.
     * @param {Error} error - The thrown error.
     * @returns {object} Next state.
     */
    static getDerivedStateFromError(error) {
        return { hasError: true, message: error?.message || "Unexpected error" };
    }

    /**
     * Log the error for diagnostics.
     * @param {Error} error - The thrown error.
     * @param {object} info - React error info.
     */
    componentDidCatch(error, info) {
        console.error("Dashboard render error:", error, info);
    }

    /**
     * Reload the renderer to recover.
     */
    handleReload = () => {
        window.location.reload();
    };

    /**
     * @returns {JSX.Element} The children or a fallback UI.
     */
    render() {
        if (!this.state.hasError) {
            return this.props.children;
        }
        return (
            <div className="flex min-h-screen items-center justify-center p-8">
                <div className="max-w-md rounded-2xl border border-red-300 bg-white/90 p-6 text-center shadow-lg dark:border-red-900 dark:bg-slate-900/90">
                    <h1 className="font-display text-xl font-semibold text-ember">
                        The dashboard hit an error
                    </h1>
                    <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                        Monitoring on the server keeps running. Reload to restore the view.
                    </p>
                    <p className="mt-2 break-words text-xs text-slate-400 dark:text-slate-500">
                        {this.state.message}
                    </p>
                    <button
                        type="button"
                        onClick={this.handleReload}
                        className="mt-4 rounded-full bg-teal px-4 py-2 text-sm font-semibold text-white"
                    >
                        Reload dashboard
                    </button>
                </div>
            </div>
        );
    }
}

export default ErrorBoundary;
