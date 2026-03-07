-- V1: Bảng lưu kế hoạch Kids content (backend/db.py).
CREATE TABLE IF NOT EXISTS saved_kids_plans (
    id UUID PRIMARY KEY,
    title VARCHAR(255),
    profile JSONB NOT NULL,
    plan JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
