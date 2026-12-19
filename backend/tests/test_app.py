#!/usr/bin/python3
import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch

import mongomock

# Do not initialize a real MongoDB client during app import.
with patch("flask_pymongo.PyMongo", return_value=SimpleNamespace(db=None)):
    import app as app_module
from app import app


class OrdaSysTests(unittest.TestCase):
    def setUp(self):
        self.mongo_client = mongomock.MongoClient()
        self.db = self.mongo_client.db
        mongo_patch = patch.object(app_module, "mongo", SimpleNamespace(db=self.db))
        mongo_patch.start()
        self.addCleanup(mongo_patch.stop)
        self.addCleanup(self.mongo_client.close)
        app.config['TESTING'] = True
        self.app = app.test_client()

    def seed_order(self, status="Collected"):
        self.db.orders.insert_one({
            "order_id": "1", "customer_id": "c1", "items": [],
            "total": 0, "date": "2024-04-15", "status": status
        })

    def test_delete_order(self):
        # Pre-populate mock data
        self.db.orders.insert_one({'order_id': '1', 'details': 'Some details'})
        
        # Perform the test
        response = self.app.delete('/api/v1/orders/1')
        self.assertEqual(response.status_code, 200)

        # Verify deletion
        result = self.db.orders.find_one({'order_id': '1'})
        self.assertIsNone(result)

    def test_get_orders(self):
        """Test the /api/v1/orders GET endpoint"""
        # Assuming you have a function to insert data for testing
        self.db.orders.insert_one({'order_id': '1', 'customer_id': 'c1', 'items': [], 'total': 0, 'date': '2024-04-15', 'status': 'Collected'})

        response = self.app.get('/api/v1/orders')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Collected', str(response.data))

    def test_post_order(self):
        """Test the /api/v1/orders POST endpoint"""
        order_data = {
            'customer_id': 'c1',
            'items': [{'item_id': 'i1', 'name': 'Tea', 'quantity': 1, 'price': 10.0}],
            'total': 10.0,
            'date': '2024-04-15',
            'status': 'Pending'
        }
        response = self.app.post('/api/v1/orders', json=order_data)
        self.assertEqual(response.status_code, 201)
        self.assertIn('Pending', str(response.data))

    def test_get_customer(self):
        """Test the /api/v1/customers/<customer_id> GET endpoint"""
        self.db.customers.insert_one({'customer_id': 'c1', 'name': 'John Doe', 'email': 'john@example.com', 'password': 'hashedpass', 'address': '123 Elm St'})

        response = self.app.get('/api/v1/customers/c1')
        self.assertEqual(response.status_code, 200)
        self.assertIn('John Doe', str(response.data))

    def test_register_customer(self):
        """Test the /api/v1/customers POST endpoint for registering a new customer"""
        new_customer = {
            'name': 'Alice Smith',
            'email': 'alice@example.com',
            'password': 'securePassword123',
            'address': '456 Tree St'
        }
        response = self.app.post('/api/v1/customers', json=new_customer)
        self.assertEqual(response.status_code, 201)
        self.assertIn('Alice Smith', str(response.data))

    def test_update_order(self):
        """Test the /api/v1/orders/<order_id> PUT endpoint for updating an existing order"""
        self.seed_order()
        update_data = {
            'status': 'Shipped'
        }
        response = self.app.put('/api/v1/orders/1', json=update_data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.db.orders.find_one({'order_id': '1'})['status'], 'Shipped')

    def test_get_order_status(self):
        """Test the /api/v1/orders/<order_id>/status GET endpoint"""
        self.seed_order()
        response = self.app.get('/api/v1/orders/1/status')
        self.assertEqual(response.status_code, 200)
        # Check for specific status in the response
        response_data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(response_data['status'], 'Collected')

    def test_update_order_status(self):
        """Test the /api/v1/orders/<order_id>/status PUT endpoint"""
        self.seed_order()
        status_update = {'status': 'Delivered'}
        response = self.app.put('/api/v1/orders/1/status', json=status_update)
        self.assertEqual(response.status_code, 200)
        response_data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(response_data['status'], 'Delivered')
        persisted = self.db.orders.find_one({'order_id': '1'})
        self.assertEqual(persisted['status'], 'Delivered')
        self.assertEqual(response_data['_id'], str(persisted['_id']))
        self.assertEqual(response_data['order_id'], persisted['order_id'])


if __name__ == '__main__':
    unittest.main()
