"use client";

import React from "react";
import { motion } from "framer-motion";
import { LucideIcon, CheckCircle2, CircleDashed, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";

export type AgentStatus = "idle" | "running" | "completed" | "error";

interface AgentCardProps {
    name: string;
    description: string;
    icon: LucideIcon;
    status: AgentStatus;
    confidence?: number;
    error?: string;
    lastUpdate?: string;
    className?: string;
}

export const AgentCard: React.FC<AgentCardProps> = ({
    name,
    description,
    icon: Icon,
    status,
    confidence,
    error,
    lastUpdate,
    className,
}) => {
    const getStatusColor = () => {
        switch (status) {
            case "running":
                return "text-google-blue shadow-[0_0_15px_rgba(138,180,248,0.3)]";
            case "completed":
                return "text-google-green";
            case "error":
                return "text-google-red";
            default:
                return "text-muted";
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ y: -4 }}
            className={cn(
                "glass p-5 rounded-2xl flex flex-col gap-4 relative overflow-hidden group",
                status === "running" && "border-google-blue/30 bg-google-blue/5",
                className
            )}
        >
            <div className="flex items-start justify-between">
                <div className={cn("p-3 rounded-xl bg-surface", getStatusColor())}>
                    <Icon className="w-6 h-6" />
                </div>
                <div className="flex items-center gap-2">
                    {status === "running" && (
                        <CircleDashed className="w-5 h-5 text-google-blue animate-spin" />
                    )}
                    {status === "completed" && (
                        <CheckCircle2 className="w-5 h-5 text-google-green" />
                    )}
                    {status === "error" && (
                        <AlertCircle className="w-5 h-5 text-google-red" />
                    )}
                </div>
            </div>

            <div>
                <h3 className="text-lg font-semibold text-foreground group-hover:text-google-blue transition-colors">
                    {name}
                </h3>
                <p className="text-sm text-muted line-clamp-2 mt-1">{description}</p>
                {error && (
                    <p className="text-xs text-google-red/80 font-medium mt-2 bg-google-red/5 p-2 rounded-lg border border-google-red/20 italic line-clamp-2">
                        {error}
                    </p>
                )}
            </div>

            {(confidence !== undefined || lastUpdate) && (
                <div className="mt-auto pt-4 border-t border-border-subtle flex justify-between items-center text-xs">
                    {confidence !== undefined && (
                        <div className="flex flex-col gap-1">
                            <span className="text-muted uppercase tracking-wider font-bold">Confidence</span>
                            <span className={cn(
                                "font-mono font-bold text-sm",
                                confidence > 0.8 ? "text-google-green" : confidence > 0.6 ? "text-google-yellow" : "text-google-red"
                            )}>
                                {(confidence * 100).toFixed(0)}%
                            </span>
                        </div>
                    )}
                    {lastUpdate && (
                        <div className="text-right flex flex-col gap-1">
                            <span className="text-muted uppercase tracking-wider font-bold">Last Step</span>
                            <span className="text-foreground">{lastUpdate}</span>
                        </div>
                    )}
                </div>
            )}

            {/* Decorative background glow */}
            {status === "running" && (
                <div className="absolute -right-4 -top-4 w-24 h-24 bg-google-blue/10 rounded-full blur-3xl animate-pulse" />
            )}
        </motion.div>
    );
};
