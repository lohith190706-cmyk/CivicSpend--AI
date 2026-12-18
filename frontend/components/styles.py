"""Shared styling and header components for the CivicSpend AI Streamlit UI."""

import streamlit as st


def apply_theme() -> None:
    """Apply clean government intelligence platform styling."""
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 2rem;
                padding-bottom: 2.5rem;
                max-width: 1120px;
            }
            .civic-hero {
                background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
                color: #f8fafc;
                padding: 1.75rem 2rem;
                border-radius: 10px;
                border-left: 5px solid #3b82f6;
                margin-bottom: 1.5rem;
            }
            .civic-hero h1 {
                margin: 0 0 0.4rem 0;
                font-size: 1.85rem;
                font-weight: 700;
                color: #f8fafc;
            }
            .civic-hero p {
                margin: 0;
                color: #cbd5e1;
                font-size: 1rem;
                line-height: 1.5;
            }
            .civic-card {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 1.15rem 1.25rem;
                height: 100%;
            }
            .civic-card h4 {
                margin-top: 0;
                margin-bottom: 0.4rem;
                color: #0f172a;
                font-size: 1.05rem;
            }
            .civic-card p {
                margin: 0;
                color: #475569;
                font-size: 0.92rem;
                line-height: 1.45;
            }
            .civic-badge {
                display: inline-block;
                background-color: #dbeafe;
                color: #1e40af;
                font-size: 0.75rem;
                font-weight: 600;
                padding: 0.2rem 0.6rem;
                border-radius: 999px;
                margin-bottom: 0.65rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str, badge: str = "VERSION 1.0 FOUNDATION") -> None:
    """Render a consistent top banner across pages."""
    st.markdown(
        f"""
        <div class="civic-hero">
            <span class="civic-badge">{badge}</span>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
