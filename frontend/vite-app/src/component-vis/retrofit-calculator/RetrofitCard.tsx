import React from "react";

import './retrofit.css';

interface RetrofitCardProps {
    title: string;
    subtitle?: React.ReactNode;
    children: React.ReactNode;
    className?: string;
}

// Result card with a uniform title and optional subtitle.
const RetrofitCard: React.FC<RetrofitCardProps> = ({title, subtitle, children, className}: RetrofitCardProps) => (
    <div className={"card solution mt-5" + (className ? " " + className : "")}>
        <h2>{title}</h2>
        {subtitle && <p className="card-subtitle">{subtitle}</p>}
        {children}
    </div>
);

export default RetrofitCard;
