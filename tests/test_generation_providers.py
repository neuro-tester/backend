import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from src.application.common.exceptions import ModelProviderUnavailable
from src.application.dto.neuro import Step
from src.application.services_agents.spec_context import SpecContextProvider
from src.config import config
from src.infrastructure.neuro_clients import retrieval_model
from src.infrastructure.neuro_clients.timeweb_factory import create_timeweb_chat, create_timeweb_embeddings


class GenerationProviderTests(IsolatedAsyncioTestCase):
    async def test_ollama_builds_and_searches_context_without_timeweb(self):
        content = json.dumps({"paths": {
            "/health": {"get": {"operationId": "healthCheck"}},
            "/catalog/items": {"get": {"operationId": "readCatalogItem"}},
        }})
        factory = Mock(side_effect=AssertionError("Timeweb must not provide embeddings for Ollama"))
        provider = SpecContextProvider(retrieval_model.RetrievalModelClient(factory))
        with patch.object(config, "AGENT_LLM_PROVIDER", " Ollama "), patch.object(config, "RETRIEVER_K", 1):
            await provider.build([content])
            results = provider.search("read catalog item")
        factory.assert_not_called()
        self.assertFalse(provider.is_empty)
        self.assertEqual(results[0].metadata, {"path": "/catalog/items", "method": "GET"})

    async def test_exact_root_operation_outranks_similar_description(self):
        content = json.dumps({"paths": {
            "/orders": {"get": {"summary": "Read home page"}},
            "/": {"get": {}},
        }})
        provider = SpecContextProvider()
        with patch.object(config, "AGENT_LLM_PROVIDER", "ollama"), patch.object(config, "RETRIEVER_K", 1):
            await provider.build([content])
            results = provider.search("Read home page: GET /, expect HTTP 200")
        self.assertEqual(results[0].metadata, {"path": "/", "method": "GET"})

    async def test_local_context_without_operations_is_empty(self):
        provider = SpecContextProvider()
        with patch.object(config, "AGENT_LLM_PROVIDER", "ollama"):
            await provider.build([b'{"paths": {}}'])
        self.assertTrue(provider.is_empty)
        self.assertEqual(provider.search("read item"), [])

    async def test_missing_timeweb_credential_is_reported_without_contacting_gateway(self):
        with patch.object(config, "TIMEWEB_API_KEY", "unset"):
            with self.assertRaises(ModelProviderUnavailable):
                create_timeweb_chat()
            with self.assertRaises(ModelProviderUnavailable):
                create_timeweb_embeddings()

    async def test_integer_status_from_model_keeps_api_string_type(self):
        kwargs = {"step_order": 1, "purpose": "read", "endpoint_name": "readItem", "method": "GET",
                  "path": "/items/1", "input_data_description": "", "expected_result_description": "",
                  "response": None}
        self.assertEqual(Step(expected_status_code=404, **kwargs).expected_status_code, "404")
        self.assertEqual(Step(status_code="200", **kwargs).expected_status_code, "200")
