CREATE OR REPLACE TABLE `wfi-capstone.gold_data.standings_reconciliation` AS
SELECT
  computed.team AS team,
  computed.matches_played AS computed_played,
  official.playedGames AS official_played,
  computed.wins AS computed_wins,
  official.won AS official_wins,
  computed.draws AS computed_draws,
  official.draw AS official_draws,
  computed.losses AS computed_losses,
  official.lost AS official_losses,
  computed.points AS computed_points,
  official.points AS official_points,
  computed.goal_difference AS computed_goal_difference,
  official.goalDifference AS official_goal_difference,
  CASE
    WHEN computed.points = official.points
     AND computed.wins = official.won
     AND computed.draws = official.draw
     AND computed.losses = official.lost
     AND computed.goal_difference = official.goalDifference
    THEN TRUE
    ELSE FALSE
  END AS fully_matches_official
FROM `wfi-capstone.gold_data.team_performance` AS computed
JOIN `wfi-capstone.raw_data.wc_standings` AS official
  ON computed.team = official.team.name;