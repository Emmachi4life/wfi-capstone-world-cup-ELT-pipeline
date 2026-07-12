-- ============================================================
-- WFI Capstone: Business Questions & Answers
-- Each query includes a literal label column so the output is
-- self-explanatory without needing to read the SQL comments.
-- ============================================================

-- Q1: Which teams won the most matches?
SELECT
  'Team with the most wins' AS question,
  team,
  wins
FROM `wfi-capstone.gold_data.team_performance`
ORDER BY wins DESC
LIMIT 5;


-- Q2: Which team scored the most total goals?
SELECT
  'Team with the most total goals scored' AS question,
  team,
  goals_for AS total_goals
FROM `wfi-capstone.gold_data.team_performance`
ORDER BY goals_for DESC
LIMIT 5;


-- Q3: Average number of goals per match
SELECT
  'Average goals per completed match' AS question,
  ROUND(AVG(home_score + away_score), 2) AS avg_goals_per_match
FROM `wfi-capstone.staging_data.wc_matches_staging`
WHERE home_score IS NOT NULL AND away_score IS NOT NULL;


-- Q4: Draws vs. decisive results
SELECT
  'Draw vs decisive match breakdown' AS question,
  CASE WHEN home_score = away_score THEN 'DRAW' ELSE 'DECISIVE' END AS result_type,
  COUNT(*) AS match_count
FROM `wfi-capstone.staging_data.wc_matches_staging`
WHERE home_score IS NOT NULL AND away_score IS NOT NULL
GROUP BY result_type;


-- Q5: Each team's win percentage (home + away combined)
SELECT
  'Team win percentage (home + away combined)' AS question,
  team,
  wins,
  matches_played,
  ROUND(SAFE_DIVIDE(wins, matches_played) * 100, 1) AS win_percentage
FROM `wfi-capstone.gold_data.team_performance`
ORDER BY win_percentage DESC;


-- Q6: Number of unique teams that participated
SELECT
  'Total unique teams participating in the competition' AS question,
  COUNT(DISTINCT team) AS unique_teams
FROM (
  SELECT home_team AS team FROM `wfi-capstone.staging_data.wc_matches_staging` WHERE home_team IS NOT NULL
  UNION DISTINCT
  SELECT away_team AS team FROM `wfi-capstone.staging_data.wc_matches_staging` WHERE away_team IS NOT NULL
);