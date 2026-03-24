# Game Knowledge Base

## heuristics
- center_control: 30
- mobility: 5
- piece_advantage: 100
- king_safety: 50
- edge_penalty: -10
- double_pawn_penalty: -20
- passed_pawn_bonus: 25
- tempo_bonus: 3

## evaluation_rules
- if piece_advantage > 2 then score += 200
- if mobility < 3 then score -= 40
- if center_control > 4 then score += 60
- if king_safety < 2 then score -= 80

## constraints
- max_depth: 8
- time_limit_ms: 3000
- min_depth: 2
- quiescence_depth: 3

## fallback
- default_score: 0
- use_material_only: true
