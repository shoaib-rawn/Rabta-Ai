type Props = {
  rating: number | null | undefined;
  onRate: (rating: number) => void;
};

export const HELPFUL = 5;
export const NOT_HELPFUL = 1;

const BASE =
  "rounded-full border px-2.5 py-0.5 text-xs transition-colors " +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-jade-700";

export default function RatingButtons({ rating, onRate }: Props) {
  return (
    <div className="mt-1.5 flex gap-1.5" role="group" aria-label="Rate this answer">
      <button
        type="button"
        aria-pressed={rating === HELPFUL}
        onClick={() => onRate(HELPFUL)}
        className={`${BASE} ${
          rating === HELPFUL
            ? "border-jade-700 bg-jade-700 text-white"
            : "border-jade-100 text-slate-soft hover:border-jade-700 hover:text-jade-700"
        }`}
      >
        Helpful
      </button>
      <button
        type="button"
        aria-pressed={rating === NOT_HELPFUL}
        onClick={() => onRate(NOT_HELPFUL)}
        className={`${BASE} ${
          rating === NOT_HELPFUL
            ? "border-red-700 bg-red-700 text-white"
            : "border-jade-100 text-slate-soft hover:border-red-700 hover:text-red-700"
        }`}
      >
        Not helpful
      </button>
    </div>
  );
}
