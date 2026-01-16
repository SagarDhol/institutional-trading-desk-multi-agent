"use client";

import React, { useState } from "react";
import { Check, X, AlertCircle, MessageSquare, Target, ShieldCheck, TrendingUp, Info } from "lucide-react";
import { motion } from "framer-motion";
import { cn, formatCurrency, formatPercent } from "@/lib/utils";

interface ApprovalInterfaceProps {
    recommendation: {
        action: string;
        symbol: string;
        confidence: number;
        entry_price?: number;
        target_price?: number;
        stop_loss?: number;
        position_size: number;
        rationale: string;
    };
    onApprove: (notes: string) => void;
    onReject: (notes: string) => void;
    isLoading?: boolean;
}

export const ApprovalInterface: React.FC<ApprovalInterfaceProps> = ({
    recommendation,
    onApprove,
    onReject,
    isLoading,
}) => {
    const [notes, setNotes] = useState("");

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="glass border-google-blue/30 bg-google-blue/5 p-8 rounded-3xl max-w-4xl w-full mx-auto shadow-2xl shadow-google-blue/10"
        >
            <div className="flex items-center gap-4 mb-8">
                <div className="p-3 rounded-2xl bg-google-blue text-background">
                    <ShieldCheck className="w-6 h-6" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold">Protocol Approval Required</h2>
                    <p className="text-muted text-sm italic">Review proposed trade mechanics before execution.</p>
                </div>
            </div>

            {/* Proposed Recommendation Summary */}
            <div className="bg-surface/50 border border-border-subtle rounded-3xl p-6 mb-8 flex flex-col gap-6">
                <div className="flex items-center justify-between border-b border-border-subtle pb-4">
                    <div className="flex items-center gap-4">
                        <div className={cn(
                            "px-4 py-1.5 rounded-full text-xs font-black uppercase tracking-widest",
                            recommendation.action.toLowerCase().includes('buy') ? "bg-google-green/10 text-google-green" :
                                recommendation.action.toLowerCase().includes('sell') ? "bg-google-red/10 text-google-red" :
                                    "bg-google-blue/10 text-google-blue"
                        )}>
                            {recommendation.action.replace('_', ' ')}
                        </div>
                        <h3 className="text-2xl font-black">{recommendation.symbol}</h3>
                    </div>
                    <div className="flex flex-col items-end">
                        <span className="text-[10px] uppercase font-bold text-muted">Conviction</span>
                        <span className="text-lg font-mono font-bold text-google-blue">{(recommendation.confidence * 100).toFixed(0)}%</span>
                    </div>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase font-bold text-muted mb-1 flex items-center gap-1">
                            <Target className="w-3 h-3" /> Entry
                        </span>
                        <span className="font-bold">{recommendation.entry_price ? formatCurrency(recommendation.entry_price) : 'Market'}</span>
                    </div>
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase font-bold text-muted mb-1 flex items-center gap-1">
                            <TrendingUp className="w-3 h-3" /> Target
                        </span>
                        <span className="font-bold text-google-green">{recommendation.target_price ? formatCurrency(recommendation.target_price) : 'N/A'}</span>
                    </div>
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase font-bold text-muted mb-1 flex items-center gap-1">
                            <AlertCircle className="w-3 h-3" /> Stop
                        </span>
                        <span className="font-bold text-google-red">{recommendation.stop_loss ? formatCurrency(recommendation.stop_loss) : 'N/A'}</span>
                    </div>
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase font-bold text-muted mb-1 flex items-center gap-1">
                            <Info className="w-3 h-3" /> Size
                        </span>
                        <span className="font-bold">{formatPercent(recommendation.position_size)}</span>
                    </div>
                </div>

                <div className="pt-4 border-t border-border-subtle">
                    <span className="text-[10px] uppercase font-bold text-muted mb-2 block">Manager Rationale</span>
                    <p className="text-sm text-foreground leading-relaxed italic">
                        "{recommendation.rationale}"
                    </p>
                </div>
            </div>

            <div className="space-y-6">
                <div className="relative">
                    <div className="absolute top-4 left-4 text-muted">
                        <MessageSquare className="w-5 h-5" />
                    </div>
                    <textarea
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="Add internal logs or oversight commentary..."
                        className="w-full bg-surface border border-border-subtle rounded-2xl p-4 pl-12 min-h-[100px] focus:border-google-blue outline-none transition-all placeholder:text-muted/50 text-sm"
                    />
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <button
                        onClick={() => onReject(notes)}
                        disabled={isLoading}
                        className="flex items-center justify-center gap-2 py-4 rounded-2xl border border-google-red/50 text-google-red font-bold hover:bg-google-red/10 active:scale-95 transition-all disabled:opacity-50"
                    >
                        <X className="w-5 h-5" />
                        <span>REJECT</span>
                    </button>
                    <button
                        onClick={() => onApprove(notes)}
                        disabled={isLoading}
                        className="flex items-center justify-center gap-2 py-4 rounded-2xl bg-google-green text-background font-bold hover:bg-green-400 active:scale-95 transition-all shadow-lg shadow-google-green/20 disabled:opacity-50 uppercase tracking-widest"
                    >
                        <Check className="w-5 h-5" />
                        <span>APPROVE</span>
                    </button>
                </div>

                <p className="text-center text-[10px] text-muted uppercase tracking-tighter">
                    Authorized signature required. Transaction will be logged on immutable audit trail.
                </p>
            </div>
        </motion.div>
    );
};
