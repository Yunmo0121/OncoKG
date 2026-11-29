import importlib.util
import unittest

from task39_shared_text_budget import fit_prefix


@unittest.skipUnless(importlib.util.find_spec("tokenizers"), "Requires requirements-dense.txt")
class SharedTextBudgetTests(unittest.TestCase):
    def setUp(self):
        from tokenizers import Tokenizer, models, pre_tokenizers, processors

        vocabulary = ["[UNK]", "[CLS]", "[SEP]", "café", "gene", "context", "T790", "##M"]
        self.tokenizer = Tokenizer(models.WordPiece(
            {word: index for index, word in enumerate(vocabulary)}, unk_token="[UNK]",
        ))
        self.tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
        self.tokenizer.post_processor = processors.TemplateProcessing(
            single="[CLS] $A [SEP]", special_tokens=[("[CLS]", 1), ("[SEP]", 2)],
        )

    def test_prefix_preserves_unicode_offsets_and_special_token_budget(self):
        prefix, audit = fit_prefix("café gene context", self.tokenizer, 4)
        self.assertEqual(prefix, "café gene")
        self.assertEqual(audit["original_tokens"], 5)
        self.assertEqual(len(self.tokenizer.encode(prefix).ids), audit["retained_tokens"])
        self.assertEqual(audit["retained_tokens"], 4)

    def test_small_inputs_are_byte_identical(self):
        text = "gene  "
        prefix, _ = fit_prefix(text, self.tokenizer, 3)
        self.assertEqual(prefix, text)

    def test_special_tokens_cannot_use_entire_budget(self):
        with self.assertRaisesRegex(ValueError, "room for a source token"):
            fit_prefix("gene context", self.tokenizer, 2)

    def test_whole_word_control_does_not_leave_partial_variant(self):
        text = "gene T790M context"
        token_prefix, _ = fit_prefix(text, self.tokenizer, 4)
        word_prefix, audit = fit_prefix(text, self.tokenizer, 4, whole_word=True)
        self.assertEqual(token_prefix, "gene T790")
        self.assertEqual(word_prefix, "gene")
        self.assertEqual(audit["retained_tokens"], 3)

    def test_whole_word_control_keeps_variant_when_it_fits(self):
        prefix, audit = fit_prefix("gene T790M context", self.tokenizer, 5, whole_word=True)
        self.assertEqual(prefix, "gene T790M")
        self.assertEqual(audit["retained_tokens"], 5)
