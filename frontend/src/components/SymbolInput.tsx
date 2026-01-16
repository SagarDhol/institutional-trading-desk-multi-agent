"use client";

import React, { useState } from "react";
import { Search, Rocket } from "lucide-react";
import { cn } from "@/lib/utils";

interface SymbolInputProps {
    onAnalyze: (symbol: string) => void;
    isLoading?: boolean;
}

export const SymbolInput: React.FC<SymbolInputProps> = ({ onAnalyze, isLoading }) => {
    const [symbol, setSymbol] = useState("");

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (symbol.trim()) {
            onAnalyze(symbol.trim().toUpperCase());
        }
    };

    return (
        <form onSubmit={handleSubmit} className="relative w-full max-w-2xl group">
            <div className="absolute inset-y-0 left-0 flex items-center pl-4 pointer-events-none">
                <Search className="w-5 h-5 text-muted group-focus-within:text-google-blue transition-colors" />
            </div>
            <input
                type="text"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
                placeholder="Enter Stock Symbol (e.g. AAPL, TSLA, NVDA)"
                className={cn(
                    "w-full py-4 pl-12 pr-32 bg-secondary border border-border-subtle rounded-2xl",
                    "text-foreground placeholder:text-muted outline-none",
                    "focus:border-google-blue focus:ring-1 focus:ring-google-blue/20 transition-all",
                    "text-lg shadow-xl shadow-black/20"
                )}
                disabled={isLoading}
            />
            <button
                type="submit"
                disabled={isLoading || !symbol.trim()}
                className={cn(
                    "absolute right-2 top-2 bottom-2 px-6 rounded-xl flex items-center gap-2",
                    "bg-google-blue text-background font-semibold transition-all",
                    "hover:bg-blue-400 active:scale-95 disabled:opacity-50 disabled:scale-100 disabled:pointer-events-none"
                )}
            >
                {isLoading ? (
                    <div className="w-5 h-5 border-2 border-background/30 border-t-background rounded-full animate-spin" />
                ) : (
                    <>
                        <span>Analyze</span>
                        <Rocket className="w-4 h-4" />
                    </>
                )}
            </button>
        </form>
    );
};
