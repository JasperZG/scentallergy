import Badge from "../ui/Badge";

interface RiskBadgeProps {
  level: "high" | "medium" | "low";
}

export default function RiskBadge({ level }: RiskBadgeProps) {
  return <Badge variant={level}>{level}</Badge>;
}
