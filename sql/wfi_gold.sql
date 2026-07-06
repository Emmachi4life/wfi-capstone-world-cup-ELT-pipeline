CREATE OR REPLACE TABLE `wfi-capstone.gold_data.team_performance` AS
WITH completed_matches AS (
  SELECT *
  FROM `wfi-capstone.staging_data.wc_matches_staging`
  WHERE home_score IS NOT NULL AND away_score IS NOT NULL
),
team_matches AS (
  SELECT
    home_team AS team,
    home_score AS goals_for,
    away_score AS goals_against,
    CASE
      WHEN home_score > away_score THEN 'WIN'
      WHEN home_score < away_score THEN 'LOSS'
      ELSE 'DRAW'
    END AS result
  FROM completed_matches

  UNION ALL

  SELECT
    away_team AS team,
    away_score AS goals_for,
    home_score AS goals_against,
    CASE
      WHEN away_score > home_score THEN 'WIN'
      WHEN away_score < home_score THEN 'LOSS'
      ELSE 'DRAW'
    END AS result
  FROM completed_matches
)
SELECT
  team,
  COUNT(*) AS matches_played,
  SUM(CASE WHEN result = 'WIN' THEN 1 ELSE 0 END) AS wins,
  SUM(CASE WHEN result = 'DRAW' THEN 1 ELSE 0 END) AS draws,
  SUM(CASE WHEN result = 'LOSS' THEN 1 ELSE 0 END) AS losses,
  SUM(goals_for) AS goals_for,
  SUM(goals_against) AS goals_against,
  SUM(goals_for) - SUM(goals_against) AS goal_difference,
  (SUM(CASE WHEN result = 'WIN' THEN 1 ELSE 0 END) * 3)
    + SUM(CASE WHEN result = 'DRAW' THEN 1 ELSE 0 END) AS points
FROM team_matches
GROUP BY team
ORDER BY points DESC, goal_difference DESC;