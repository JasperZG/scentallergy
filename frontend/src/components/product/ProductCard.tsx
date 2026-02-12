import { Link } from "react-router-dom";
import Badge from "../ui/Badge";
import type { Product } from "../../types/product";

interface ProductCardProps {
  product: Product;
}

export default function ProductCard({ product }: ProductCardProps) {
  const topNotes = product.notes_top ?? [];
  const heartNotes = product.notes_heart ?? [];

  return (
    <Link
      to={`/products/${product.id}`}
      className="block rounded-lg border border-gray-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold text-gray-900">{product.name}</h3>
          <p className="text-sm text-gray-500">{product.brand}</p>
        </div>
        {product.concentration_type && (
          <Badge variant="purple">{product.concentration_type}</Badge>
        )}
      </div>

      <div className="mt-3 flex flex-wrap gap-2 text-xs text-gray-500">
        {product.year_released && <span>{product.year_released}</span>}
        {product.scent_family && (
          <>
            <span>&middot;</span>
            <span className="capitalize">{product.scent_family}</span>
          </>
        )}
        {product.gender_target && (
          <>
            <span>&middot;</span>
            <span className="capitalize">{product.gender_target}</span>
          </>
        )}
      </div>

      {(topNotes.length > 0 || heartNotes.length > 0) && (
        <div className="mt-3 flex flex-wrap gap-1">
          {[...topNotes, ...heartNotes].slice(0, 6).map((note, i) => (
            <span
              key={`${i}-${note}`}
              className="rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-600"
            >
              {note}
            </span>
          ))}
          {topNotes.length + heartNotes.length > 6 && (
            <span className="text-xs text-gray-400">
              +{topNotes.length + heartNotes.length - 6} more
            </span>
          )}
        </div>
      )}
    </Link>
  );
}
