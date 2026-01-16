"use client";

import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ListChecks, Clock, User, Bot, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";

interface Message {
    content: string;
    type?: string;
    role?: string;
    additional_kwargs?: Record<string, any>;
}

interface AuditTrailProps {
    messages: Message[];
    className?: string;
}

export const AuditTrail: React.FC<AuditTrailProps> = ({ messages, className }) => {
    if (!messages || messages.length === 0) return null;

    return (
        <div className={cn("flex flex-col gap-4", className)}>
            <div className="flex items-center gap-2 text-muted uppercase tracking-[0.2em] text-[10px] font-black mb-2">
                <ListChecks className="w-3 h-3 text-google-blue" />
                <span>Protocol Audit Trail</span>
            </div>

            <div className="relative flex flex-col gap-4 pl-6 border-l border-border-subtle ml-2">
                <AnimatePresence initial={false}>
                    {messages.map((msg, idx) => {
                        const isSystem = msg.type === "system" || msg.role === "system";
                        const isAI = msg.type === "ai" || msg.role === "assistant" || !msg.type;
                        const isHuman = msg.type === "human" || msg.role === "user";
                        const isHalt = msg.content.includes("🛑") || msg.content.toLowerCase().includes("halt");

                        return (
                            <motion.div
                                key={idx}
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                className="relative group"
                            >
                                {/* Timeline Dot */}
                                <div className={cn(
                                    "absolute -left-[31px] top-1.5 w-3 h-3 rounded-full border-2 border-background",
                                    isHalt ? "bg-google-red" :
                                        isHuman ? "bg-google-yellow" :
                                            isAI ? "bg-google-blue" : "bg-muted"
                                )} />

                                <div className="flex flex-col gap-1">
                                    <div className="flex items-center gap-2">
                                        {isAI && <Bot className="w-3 h-3 text-google-blue" />}
                                        {isHuman && <User className="w-3 h-3 text-google-yellow" />}
                                        <span className={cn(
                                            "text-[10px] font-bold uppercase",
                                            isHalt ? "text-google-red" :
                                                isHuman ? "text-google-yellow" :
                                                    isAI ? "text-google-blue" : "text-muted"
                                        )}>
                                            {isAI ? "Agent Swarm" : isHuman ? "Lead Trader" : "System"}
                                        </span>
                                    </div>
                                    <p className={cn(
                                        "text-xs leading-relaxed transition-colors",
                                        isHalt ? "text-google-red/90 font-bold" : "text-foreground/80 group-hover:text-foreground"
                                    )}>
                                        {msg.content}
                                    </p>
                                </div>
                            </motion.div>
                        );
                    })}
                </AnimatePresence>
            </div>
        </div>
    );
};
