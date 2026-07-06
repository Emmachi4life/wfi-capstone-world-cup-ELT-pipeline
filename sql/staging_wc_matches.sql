CREATE OR REPLACE TABLE `wfi-capstone.staging_data.wc_matches_staging` AS
SELECT
  id AS match_id,
  utcDate AS match_datetime,
  status,
  stage,
  CASE
    WHEN stage = 'GROUP_STAGE' THEN CONCAT('Matchday ', CAST(matchday AS STRING))
    ELSE INITCAP(REPLACE(stage, '_', ' '))
  END AS round_label,
  `group` AS group_name,
  homeTeam.name AS home_team,
  awayTeam.name AS away_team,
  score.fullTime.home AS home_score,
  score.fullTime.away AS away_score,
  score.winner AS winner,
  score.duration AS match_duration_type,
  competition.name AS competition_name,
  season.startDate AS season_start,
  season.endDate AS season_end
FROM `wfi-capstone.raw_data.wc_matches`;