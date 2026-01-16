"use client";

import React from "react";
import { motion } from "framer-motion";
import {
    TrendingUp,
    TrendingDown,
    Minus,
    Target,
    ShieldCheck,
    Info
} from "lucide-react";
import { cn, formatCurrency, formatPercent } from "@/lib/utils";

interface RecommendationViewProps {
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
}

export const RecommendationView: React.FC<RecommendationViewProps> = ({ recommendation }) => {
    const isBuy = recommendation.action.toLowerCase().includes("buy");
    const isSell = recommendation.action.toLowerCase().includes("sell");

    const getActionColor = () => {
        if (isBuy) return "text-google-green bg-google-green/10 border-google-green/30";
        if (isSell) return "text-google-red bg-google-red/10 border-google-red/30";
        return "text-google-yellow bg-google-yellow/10 border-google-yellow/30";
    };

    const getActionIcon = () => {
        if (isBuy) return <TrendingUp className="w-8 h-8" />;
        if (isSell) return <TrendingDown className="w-8 h-8" />;
        return <Minus className="w-8 h-8" />;
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass border-border-subtle p-8 rounded-3xl w-full max-w-5xl mx-auto flex flex-col gap-8 shadow-2xl"
        >
            {/* Header Result */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 pb-8 border-b border-border-subtle">
                <div className="flex items-center gap-6">
                    <div className={cn("p-4 rounded-2xl border flex items-center justify-center", getActionColor())}>
                        {getActionIcon()}
                    </div>
                    <div>
                        <span className="text-muted uppercase tracking-widest text-xs font-bold">Consensus Decision</span>
                        <h2 className="text-4xl font-black uppercase tracking-tight flex items-center gap-3">
                            {recommendation.action.replace("_", " ")}
                            <span className="text-google-blue">{recommendation.symbol}</span>
                        </h2>
                    </div>
                </div>

                <div className="flex flex-col items-end">
                    <span className="text-muted uppercase tracking-widest text-xs font-bold mb-1">Total Confidence</span>
                    <div className="flex items-baseline gap-1">
                        <span className="text-4xl font-black text-foreground">{(recommendation.confidence * 100).toFixed(0)}</span>
                        <span className="text-muted text-xl">%</span>
                    </div>
                </div>
            </div>

            {/* Details Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <DetailItem
                    icon={<Target className="w-4 h-4 text-google-blue" />}
                    label="Entry Target"
                    value={recommendation.entry_price ? formatCurrency(recommendation.entry_price) : "Market"}
                />
                <DetailItem
                    icon={<TrendingUp className="w-4 h-4 text-google-green" />}
                    label="Profit Target"
                    value={recommendation.target_price ? formatCurrency(recommendation.target_price) : "TBD"}
                />
                <DetailItem
                    icon={<TrendingDown className="w-4 h-4 text-google-red" />}
                    label="Stop Loss"
                    value={recommendation.stop_loss ? formatCurrency(recommendation.stop_loss) : "None"}
                />
                <DetailItem
                    icon={<ShieldCheck className="w-4 h-4 text-google-yellow" />}
                    label="Position Size"
                    value={formatPercent(recommendation.position_size)}
                />
            </div>

            {/* Rationale */}
            <div className="bg-surface/50 border border-border-subtle p-6 rounded-2xl relative">
                <div className="absolute top-4 right-4 text-muted/30">
                    <Info className="w-12 h-12" />
                </div>
                <h4 className="text-sm font-bold text-muted uppercase tracking-widest mb-3">Strategic Rationale</h4>
                <p className="text-foreground leading-relaxed whitespace-pre-wrap">
                    {recommendation.rationale}
                </p>
            </div>

            <div className="flex items-center justify-center gap-2 text-xs text-muted">
                <ShieldCheck className="w-4 h-4" />
                <span>Verified by Risk Management Swarm</span>
            </div>
        </motion.div>
    );
};

const DetailItem = ({ icon, label, value }: { icon: React.ReactNode, label: string, value: string }) => (
    <div className="p-4 rounded-2xl bg-secondary border border-border-subtle flex flex-col gap-2">
        <div className="flex items-center gap-2 text-muted text-xs uppercase font-bold tracking-wider">
            {icon}
            {label}
        </div>
        <div className="text-xl font-black tracking-tight">{value}</div>
    </div>
);
