import type { ActivityQuestion } from "../types";

type ActivityPromptProps = {
  question: ActivityQuestion | null;
  selectedOption: string;
  onSelect: (value: string) => void;
};

export default function ActivityPrompt({
  question,
  selectedOption,
  onSelect
}: ActivityPromptProps) {
  if (!question) {
    return null;
  }

  return (
    <div className="panel">
      <h3>In-class activity</h3>
      <p className="question-text">{question.question}</p>
      <div className="options">
        {question.options.map((option, index) => {
          const value = String.fromCharCode(65 + index);
          return (
            <button
              key={option}
              className={
                selectedOption === value ? "option option-selected" : "option"
              }
              onClick={() => onSelect(value)}
              type="button"
            >
              {value}. {option}
            </button>
          );
        })}
      </div>
    </div>
  );
}
