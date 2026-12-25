-- Создание таблицы
CREATE TABLE IF NOT EXISTS marketing_ab (
    user_id BIGINT PRIMARY KEY,
    test_group TEXT NOT NULL,
    converted BOOLEAN NOT NULL,
    total_ads INTEGER NOT NULL,
    most_ads_day TEXT NOT NULL,
    most_ads_hour INTEGER NOT NULL
);

-- Конверсия по группам
SELECT
    test_group,
    COUNT(*) AS users,
    SUM(converted::int) AS conversions,
    ROUND(AVG(converted::int)::numeric, 5) AS conversion_rate
FROM marketing_ab
GROUP BY test_group
ORDER BY test_group;

-- Конверсия по дням недели 
SELECT
    most_ads_day,
    COUNT(*) AS users,
    SUM(converted::int) AS conversions,
    ROUND(AVG(converted::int)::numeric, 5) AS conversion_rate
FROM marketing_ab
GROUP BY most_ads_day
ORDER BY conversion_rate DESC;

-- Конверсия по часам
SELECT
    most_ads_hour,
    COUNT(*) AS users,
    SUM(converted::int) AS conversions,
    ROUND(AVG(converted::int)::numeric, 5) AS conversion_rate
FROM marketing_ab
GROUP BY most_ads_hour
ORDER BY most_ads_hour;

-- Бинирование по total ads (порог усталости)
SELECT
    CASE
        WHEN total_ads BETWEEN 1 AND 5 THEN '1-5'
        WHEN total_ads BETWEEN 6 AND 10 THEN '6-10'
        WHEN total_ads BETWEEN 11 AND 20 THEN '11-20'
        WHEN total_ads BETWEEN 21 AND 50 THEN '21-50'
        WHEN total_ads BETWEEN 51 AND 100 THEN '51-100'
        ELSE '100+'
    END AS ads_bin,
    COUNT(*) AS users,
    SUM(converted::int) AS conversions,
    ROUND(AVG(converted::int)::numeric, 5) AS conversion_rate
FROM marketing_ab
GROUP BY ads_bin
ORDER BY MIN(total_ads);