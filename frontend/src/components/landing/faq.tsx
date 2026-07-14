import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const FAQS = [
  {
    question: "Do I need an OpenAI API key to try Veris Studio?",
    answer:
      "No. Demo mode ships with a bundled SQLite database and pre-generated reports created entirely with the built-in mock LLM provider — no external API key or network access required.",
  },
  {
    question: "What LLM providers does Veris support?",
    answer:
      "OpenAI and Anthropic today, plus a mock provider for tests and demos. New providers register through a small factory interface — no changes to the evaluation engine required.",
  },
  {
    question: "How does regression detection decide what's a baseline?",
    answer:
      "Baseline selection is pluggable — latest successful run, best-by-metric, a named tag, or a specific run id — configured per task, not hardcoded.",
  },
  {
    question: "Can I self-host this?",
    answer:
      "Yes. The included Docker Compose stack runs the API, a background worker, Redis, nginx, Prometheus, and Grafana with one command.",
  },
  {
    question: "Is the frontend open source?",
    answer:
      "Veris Studio lives in the same repository as the rest of the platform, under the same license, with its own clean-architecture layer (services, hooks, components).",
  },
];

export function Faq() {
  return (
    <section id="faq" className="mx-auto max-w-3xl px-6 py-24">
      <div className="mx-auto mb-10 max-w-2xl text-center">
        <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Frequently asked questions
        </h2>
      </div>
      <Accordion type="single" collapsible className="w-full">
        {FAQS.map((faq) => (
          <AccordionItem key={faq.question} value={faq.question}>
            <AccordionTrigger className="text-left">{faq.question}</AccordionTrigger>
            <AccordionContent className="text-muted-foreground">{faq.answer}</AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </section>
  );
}
