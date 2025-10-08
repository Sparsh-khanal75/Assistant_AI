import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import '@/App.css';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Package, TrendingUp, AlertTriangle, ShoppingCart, User, LogOut, Menu, BarChart3, Shield } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token) {
      fetchProfile();
    }
  }, [token]);

  const fetchProfile = async () => {
    try {
      const response = await axios.get(`${API}/auth/profile`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setUser(response.data);
    } catch (error) {
      console.error('Profile fetch error:', error);
      handleLogout();
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  if (!token) {
    return <AuthPage setToken={setToken} setUser={setUser} />;
  }

  return (
    <BrowserRouter>
      <div className="app-container">
        <Navbar user={user} onLogout={handleLogout} />
        <Routes>
          <Route path="/" element={<Dashboard token={token} />} />
          <Route path="/inventory" element={<Inventory token={token} />} />
          <Route path="/forecast" element={<SalesForecast token={token} />} />
          <Route path="/risk" element={<RiskAssessment token={token} />} />
          <Route path="/recommendations" element={<Recommendations token={token} />} />
          <Route path="/profile" element={<Profile user={user} />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

// ===== AUTH PAGE =====
function AuthPage({ setToken, setUser }) {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    name: '',
    business_name: ''
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      if (isLogin) {
        const response = await axios.post(`${API}/auth/login`, {
          email: formData.email,
          password: formData.password
        });
        localStorage.setItem('token', response.data.access_token);
        setToken(response.data.access_token);
        setUser(response.data.user);
      } else {
        await axios.post(`${API}/auth/register`, formData);
        setIsLogin(true);
        setError('Registration successful! Please login.');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-background">
        <img 
          src="https://images.pexels.com/photos/34207364/pexels-photo-34207364.jpeg" 
          alt="Warehouse" 
        />
      </div>
      <div className="auth-content">
        <Card className="auth-card" data-testid="auth-card">
          <CardHeader className="auth-header">
            <div className="auth-logo">
              <Package size={40} />
            </div>
            <CardTitle className="auth-title">
              {isLogin ? 'Welcome Back' : 'Create Account'}
            </CardTitle>
            <CardDescription className="auth-description">
              MSME Inventory Management System
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="auth-form">
              {!isLogin && (
                <>
                  <div className="form-group">
                    <Label htmlFor="name" data-testid="name-label">Full Name</Label>
                    <Input
                      id="name"
                      data-testid="name-input"
                      value={formData.name}
                      onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                      required
                    />
                  </div>
                  <div className="form-group">
                    <Label htmlFor="business_name" data-testid="business-name-label">Business Name</Label>
                    <Input
                      id="business_name"
                      data-testid="business-name-input"
                      value={formData.business_name}
                      onChange={(e) => setFormData({ ...formData, business_name: e.target.value })}
                      required
                    />
                  </div>
                </>
              )}
              <div className="form-group">
                <Label htmlFor="email" data-testid="email-label">Email</Label>
                <Input
                  id="email"
                  type="email"
                  data-testid="email-input"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <Label htmlFor="password" data-testid="password-label">Password</Label>
                <Input
                  id="password"
                  type="password"
                  data-testid="password-input"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  required
                />
              </div>
              
              {error && (
                <Alert variant={error.includes('successful') ? 'default' : 'destructive'} data-testid="error-alert">
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <Button 
                type="submit" 
                className="auth-submit-btn"
                data-testid="submit-button"
                disabled={loading}
              >
                {loading ? 'Processing...' : (isLogin ? 'Login' : 'Register')}
              </Button>

              <div className="auth-toggle">
                <button
                  type="button"
                  onClick={() => {
                    setIsLogin(!isLogin);
                    setError('');
                  }}
                  data-testid="toggle-auth-button"
                  className="toggle-link"
                >
                  {isLogin ? "Don't have an account? Register" : 'Already have an account? Login'}
                </button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

// ===== NAVBAR =====
function Navbar({ user, onLogout }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <nav className="navbar" data-testid="navbar">
      <div className="navbar-container">
        <div className="navbar-brand">
          <Package size={28} />
          <span className="navbar-title">BizTrack</span>
          {user && <span className="navbar-subtitle">{user.business_name}</span>}
        </div>
        
        <button 
          className="navbar-toggle"
          onClick={() => setIsOpen(!isOpen)}
          data-testid="navbar-toggle"
        >
          <Menu size={24} />
        </button>

        <div className={`navbar-links ${isOpen ? 'open' : ''}`}>
          <a href="/" data-testid="nav-dashboard"><BarChart3 size={18} /> Dashboard</a>
          <a href="/inventory" data-testid="nav-inventory"><Package size={18} /> Inventory</a>
          <a href="/forecast" data-testid="nav-forecast"><TrendingUp size={18} /> Forecast</a>
          <a href="/risk" data-testid="nav-risk"><Shield size={18} /> Risk</a>
          <a href="/recommendations" data-testid="nav-recommendations"><AlertTriangle size={18} /> Recommendations</a>
          <a href="/profile" data-testid="nav-profile"><User size={18} /> Profile</a>
          <button onClick={onLogout} data-testid="logout-button" className="logout-btn">
            <LogOut size={18} /> Logout
          </button>
        </div>
      </div>
    </nav>
  );
}

// ===== DASHBOARD =====
function Dashboard({ token }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/dashboard/stats`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setStats(response.data);
    } catch (error) {
      console.error('Stats fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading" data-testid="loading">Loading...</div>;

  return (
    <div className="page-container" data-testid="dashboard">
      <div className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-description">Overview of your business metrics</p>
      </div>

      <div className="stats-grid">
        <Card className="stat-card" data-testid="total-products-card">
          <CardHeader>
            <div className="stat-icon" style={{background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'}}>
              <Package size={24} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="stat-value" data-testid="total-products-value">{stats?.total_products || 0}</div>
            <div className="stat-label">Total Products</div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="inventory-value-card">
          <CardHeader>
            <div className="stat-icon" style={{background: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)'}}>
              <ShoppingCart size={24} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="stat-value" data-testid="inventory-value">${stats?.inventory_value || 0}</div>
            <div className="stat-label">Inventory Value</div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="low-stock-card">
          <CardHeader>
            <div className="stat-icon" style={{background: 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)'}}>
              <AlertTriangle size={24} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="stat-value" data-testid="low-stock-value">{stats?.low_stock_alerts || 0}</div>
            <div className="stat-label">Low Stock Alerts</div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="total-sales-card">
          <CardHeader>
            <div className="stat-icon" style={{background: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)'}}>
              <TrendingUp size={24} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="stat-value" data-testid="total-sales-value">${stats?.total_sales || 0}</div>
            <div className="stat-label">Total Sales</div>
          </CardContent>
        </Card>
      </div>

      <div className="dashboard-banner">
        <img src="https://images.unsplash.com/photo-1608222351212-18fe0ec7b13b" alt="Analytics" />
        <div className="banner-overlay">
          <h2>Smart Business Insights</h2>
          <p>AI-powered analytics for your MSME</p>
        </div>
      </div>
    </div>
  );
}

// ===== INVENTORY =====
function Inventory({ token }) {
  const [products, setProducts] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    sku: '',
    category: '',
    quantity: 0,
    reorder_level: 10,
    price: 0
  });

  useEffect(() => {
    fetchProducts();
    fetchAlerts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/inventory`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setProducts(response.data);
    } catch (error) {
      console.error('Products fetch error:', error);
    }
  };

  const fetchAlerts = async () => {
    try {
      const response = await axios.get(`${API}/inventory/alerts`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setAlerts(response.data.alerts);
    } catch (error) {
      console.error('Alerts fetch error:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingProduct) {
        await axios.put(`${API}/inventory/${editingProduct.id}`, formData, {
          headers: { Authorization: `Bearer ${token}` }
        });
      } else {
        await axios.post(`${API}/inventory`, formData, {
          headers: { Authorization: `Bearer ${token}` }
        });
      }
      setShowForm(false);
      setEditingProduct(null);
      setFormData({ name: '', sku: '', category: '', quantity: 0, reorder_level: 10, price: 0 });
      fetchProducts();
      fetchAlerts();
    } catch (error) {
      console.error('Submit error:', error);
    }
  };

  const handleDelete = async (productId) => {
    if (!window.confirm('Delete this product?')) return;
    try {
      await axios.delete(`${API}/inventory/${productId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchProducts();
      fetchAlerts();
    } catch (error) {
      console.error('Delete error:', error);
    }
  };

  const handleEdit = (product) => {
    setEditingProduct(product);
    setFormData({
      name: product.name,
      sku: product.sku,
      category: product.category,
      quantity: product.quantity,
      reorder_level: product.reorder_level,
      price: product.price
    });
    setShowForm(true);
  };

  return (
    <div className="page-container" data-testid="inventory-page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Inventory Management</h1>
          <p className="page-description">Manage your products and stock levels</p>
        </div>
        <Button 
          onClick={() => {
            setShowForm(!showForm);
            setEditingProduct(null);
            setFormData({ name: '', sku: '', category: '', quantity: 0, reorder_level: 10, price: 0 });
          }}
          data-testid="add-product-button"
        >
          {showForm ? 'Cancel' : 'Add Product'}
        </Button>
      </div>

      {alerts.length > 0 && (
        <Alert className="alert-warning" data-testid="low-stock-alert">
          <AlertTriangle size={18} />
          <AlertDescription>
            <strong>{alerts.length} products</strong> are running low on stock!
          </AlertDescription>
        </Alert>
      )}

      {showForm && (
        <Card className="form-card" data-testid="product-form">
          <CardHeader>
            <CardTitle>{editingProduct ? 'Edit Product' : 'Add New Product'}</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="product-form">
              <div className="form-row">
                <div className="form-group">
                  <Label htmlFor="name">Product Name</Label>
                  <Input
                    id="name"
                    data-testid="product-name-input"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <Label htmlFor="sku">SKU</Label>
                  <Input
                    id="sku"
                    data-testid="product-sku-input"
                    value={formData.sku}
                    onChange={(e) => setFormData({ ...formData, sku: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <Label htmlFor="category">Category</Label>
                  <Input
                    id="category"
                    data-testid="product-category-input"
                    value={formData.category}
                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <Label htmlFor="price">Price ($)</Label>
                  <Input
                    id="price"
                    type="number"
                    step="0.01"
                    data-testid="product-price-input"
                    value={formData.price}
                    onChange={(e) => setFormData({ ...formData, price: parseFloat(e.target.value) })}
                    required
                  />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <Label htmlFor="quantity">Quantity</Label>
                  <Input
                    id="quantity"
                    type="number"
                    data-testid="product-quantity-input"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: parseInt(e.target.value) })}
                    required
                  />
                </div>
                <div className="form-group">
                  <Label htmlFor="reorder_level">Reorder Level</Label>
                  <Input
                    id="reorder_level"
                    type="number"
                    data-testid="product-reorder-input"
                    value={formData.reorder_level}
                    onChange={(e) => setFormData({ ...formData, reorder_level: parseInt(e.target.value) })}
                    required
                  />
                </div>
              </div>
              <Button type="submit" data-testid="save-product-button">
                {editingProduct ? 'Update Product' : 'Add Product'}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="products-grid">
        {products.map((product) => (
          <Card key={product.id} className="product-card" data-testid={`product-card-${product.id}`}>
            <CardHeader>
              <div className="product-header">
                <CardTitle>{product.name}</CardTitle>
                {product.quantity <= product.reorder_level && (
                  <span className="low-stock-badge" data-testid="low-stock-badge">Low Stock</span>
                )}
              </div>
              <CardDescription>SKU: {product.sku}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="product-details">
                <div className="detail-row">
                  <span className="detail-label">Category:</span>
                  <span className="detail-value">{product.category}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Quantity:</span>
                  <span className="detail-value" data-testid="product-quantity">{product.quantity}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Reorder Level:</span>
                  <span className="detail-value">{product.reorder_level}</span>
                </div>
                <div className="detail-row">
                  <span className="detail-label">Price:</span>
                  <span className="detail-value" data-testid="product-price">${product.price}</span>
                </div>
              </div>
              <div className="product-actions">
                <Button 
                  onClick={() => handleEdit(product)} 
                  variant="outline"
                  data-testid={`edit-product-${product.id}`}
                >
                  Edit
                </Button>
                <Button 
                  onClick={() => handleDelete(product.id)} 
                  variant="destructive"
                  data-testid={`delete-product-${product.id}`}
                >
                  Delete
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {products.length === 0 && (
        <div className="empty-state" data-testid="empty-inventory">
          <Package size={48} />
          <p>No products yet. Add your first product to get started!</p>
        </div>
      )}
    </div>
  );
}

// ===== SALES FORECAST =====
function SalesForecast({ token }) {
  const [products, setProducts] = useState([]);
  const [forecast, setForecast] = useState(null);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/inventory`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setProducts(response.data);
    } catch (error) {
      console.error('Products fetch error:', error);
    }
  };

  const handleForecast = async () => {
    if (!selectedProduct) return;
    setLoading(true);
    try {
      const response = await axios.post(
        `${API}/sales/forecast?product_id=${selectedProduct}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setForecast(response.data);
    } catch (error) {
      console.error('Forecast error:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container" data-testid="forecast-page">
      <div className="page-header">
        <h1 className="page-title">Sales Forecast</h1>
        <p className="page-description">AI-powered sales predictions</p>
      </div>

      <Card className="forecast-selector" data-testid="forecast-selector">
        <CardContent className="selector-content">
          <div className="form-group" style={{flex: 1}}>
            <Label htmlFor="product-select">Select Product</Label>
            <select
              id="product-select"
              data-testid="product-select"
              className="product-select"
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
            >
              <option value="">Choose a product...</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
          <Button 
            onClick={handleForecast} 
            disabled={!selectedProduct || loading}
            data-testid="generate-forecast-button"
          >
            {loading ? 'Generating...' : 'Generate Forecast'}
          </Button>
        </CardContent>
      </Card>

      {forecast && (
        <Card className="forecast-result" data-testid="forecast-result">
          <CardHeader>
            <CardTitle>Forecast for {forecast.product_name}</CardTitle>
            <CardDescription>{forecast.forecast_period}</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="forecast-stats">
              <div className="forecast-stat">
                <div className="forecast-label">Current Sales</div>
                <div className="forecast-value" data-testid="current-sales">{forecast.current_sales} units</div>
              </div>
              <div className="forecast-stat">
                <div className="forecast-label">Predicted Sales</div>
                <div className="forecast-value" data-testid="predicted-sales">{forecast.predicted_sales} units</div>
              </div>
              <div className="forecast-stat">
                <div className="forecast-label">Growth</div>
                <div className="forecast-value growth" data-testid="growth-value">
                  {forecast.current_sales > 0 
                    ? `+${Math.round((forecast.predicted_sales - forecast.current_sales) / forecast.current_sales * 100)}%`
                    : 'New Product'
                  }
                </div>
              </div>
            </div>
            <div className="forecast-insights">
              <h3>AI Insights</h3>
              <p data-testid="forecast-insights">{forecast.insights}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {products.length === 0 && (
        <div className="empty-state">
          <TrendingUp size={48} />
          <p>Add products to your inventory to generate sales forecasts</p>
        </div>
      )}
    </div>
  );
}

// ===== RISK ASSESSMENT =====
function RiskAssessment({ token }) {
  const [products, setProducts] = useState([]);
  const [risk, setRisk] = useState(null);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [loading, setLoading] = useState(false);
  const [showReviewForm, setShowReviewForm] = useState(false);
  const [reviewData, setReviewData] = useState({ rating: 5, comment: '' });

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/inventory`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setProducts(response.data);
    } catch (error) {
      console.error('Products fetch error:', error);
    }
  };

  const handleAssessRisk = async () => {
    if (!selectedProduct) return;
    setLoading(true);
    try {
      const response = await axios.post(
        `${API}/risk/assess?product_id=${selectedProduct}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setRisk(response.data);
    } catch (error) {
      console.error('Risk assessment error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    try {
      await axios.post(
        `${API}/reviews`,
        { ...reviewData, product_id: selectedProduct },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setShowReviewForm(false);
      setReviewData({ rating: 5, comment: '' });
      handleAssessRisk();
    } catch (error) {
      console.error('Review submit error:', error);
    }
  };

  const getRiskColor = (score) => {
    if (score > 6) return '#ef4444';
    if (score > 4) return '#f59e0b';
    return '#10b981';
  };

  return (
    <div className="page-container" data-testid="risk-page">
      <div className="page-header">
        <h1 className="page-title">Risk Assessment</h1>
        <p className="page-description">Review-based risk analysis (Scale: 0-10)</p>
      </div>

      <Card className="risk-selector">
        <CardContent className="selector-content">
          <div className="form-group" style={{flex: 1}}>
            <Label htmlFor="risk-product-select">Select Product</Label>
            <select
              id="risk-product-select"
              data-testid="risk-product-select"
              className="product-select"
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
            >
              <option value="">Choose a product...</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
          <div style={{display: 'flex', gap: '10px'}}>
            <Button 
              onClick={() => setShowReviewForm(!showReviewForm)} 
              variant="outline"
              data-testid="add-review-button"
              disabled={!selectedProduct}
            >
              Add Review
            </Button>
            <Button 
              onClick={handleAssessRisk} 
              disabled={!selectedProduct || loading}
              data-testid="assess-risk-button"
            >
              {loading ? 'Assessing...' : 'Assess Risk'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {showReviewForm && (
        <Card className="review-form-card" data-testid="review-form">
          <CardHeader>
            <CardTitle>Add Product Review</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmitReview} className="review-form">
              <div className="form-group">
                <Label htmlFor="rating">Rating (1-5 stars)</Label>
                <Input
                  id="rating"
                  type="number"
                  min="1"
                  max="5"
                  data-testid="review-rating-input"
                  value={reviewData.rating}
                  onChange={(e) => setReviewData({ ...reviewData, rating: parseInt(e.target.value) })}
                  required
                />
              </div>
              <div className="form-group">
                <Label htmlFor="comment">Comment</Label>
                <textarea
                  id="comment"
                  data-testid="review-comment-input"
                  className="review-textarea"
                  value={reviewData.comment}
                  onChange={(e) => setReviewData({ ...reviewData, comment: e.target.value })}
                  required
                />
              </div>
              <Button type="submit" data-testid="submit-review-button">Submit Review</Button>
            </form>
          </CardContent>
        </Card>
      )}

      {risk && (
        <Card className="risk-result" data-testid="risk-result">
          <CardHeader>
            <CardTitle>Risk Assessment for {risk.product_name}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="risk-score-container">
              <div className="risk-score" style={{borderColor: getRiskColor(risk.risk_score)}}>
                <div className="score-value" style={{color: getRiskColor(risk.risk_score)}} data-testid="risk-score-value">
                  {risk.risk_score}/10
                </div>
                <div className="score-label">Risk Score</div>
              </div>
            </div>
            <div className="risk-analysis">
              <h3>Analysis</h3>
              <p data-testid="risk-analysis">{risk.analysis}</p>
            </div>
            <div className="risk-factors">
              <h3>Risk Factors</h3>
              <ul data-testid="risk-factors">
                {risk.factors.map((factor, idx) => (
                  <li key={idx}>{factor}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

// ===== RECOMMENDATIONS =====
function Recommendations({ token }) {
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchRecommendations = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API}/recommendations`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setRecommendations(response.data.recommendations);
    } catch (error) {
      console.error('Recommendations fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecommendations();
  }, []);

  return (
    <div className="page-container" data-testid="recommendations-page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Recommendations</h1>
          <p className="page-description">AI-powered business insights</p>
        </div>
        <Button onClick={fetchRecommendations} disabled={loading} data-testid="refresh-recommendations-button">
          {loading ? 'Loading...' : 'Refresh'}
        </Button>
      </div>

      <div className="recommendations-list">
        {recommendations.map((rec, idx) => (
          <Card key={idx} className="recommendation-card" data-testid={`recommendation-${idx}`}>
            <CardContent className="recommendation-content">
              <div className="recommendation-icon">
                <AlertTriangle size={24} />
              </div>
              <p className="recommendation-text">{rec}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {recommendations.length === 0 && !loading && (
        <div className="empty-state">
          <AlertTriangle size={48} />
          <p>No recommendations available yet</p>
        </div>
      )}
    </div>
  );
}

// ===== PROFILE =====
function Profile({ user }) {
  return (
    <div className="page-container" data-testid="profile-page">
      <div className="page-header">
        <h1 className="page-title">Profile</h1>
        <p className="page-description">Your account information</p>
      </div>

      <Card className="profile-card">
        <CardHeader>
          <div className="profile-avatar">
            <User size={48} />
          </div>
          <CardTitle data-testid="profile-name">{user?.name}</CardTitle>
          <CardDescription data-testid="profile-email">{user?.email}</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="profile-details">
            <div className="detail-row">
              <span className="detail-label">Business Name:</span>
              <span className="detail-value" data-testid="profile-business-name">{user?.business_name}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">Account Type:</span>
              <span className="detail-value">MSME</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default App;