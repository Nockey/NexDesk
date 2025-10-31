// This file provides mock data and helper functions for the frontend
// It will be replaced with real API calls, but maintains the same interface

const API_BASE_URL = 'http://localhost:8000/api/v1';

// Helper to get auth token
const getAuthToken = () => {
  return localStorage.getItem('nexdesk_token');
};

// Helper to make authenticated API calls
const apiFetch = async (endpoint, options = {}) => {
  const token = getAuthToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }

  return response.json();
};

// ========== AUTH FUNCTIONS ==========

export async function loginUser(email, password) {
  const formData = new FormData();
  formData.append('username', email); // OAuth2 uses 'username' field
  formData.append('password', password);

  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Login failed' }));
    throw new Error(error.detail || 'Invalid credentials');
  }

  const data = await response.json();
  return data; // { access_token, token_type }
}

export async function registerUser(userData) {
  return apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify(userData),
  });
}

// ========== TICKET FUNCTIONS ==========

export async function createTicket(ticketData) {
  return apiFetch('/tickets/', {
    method: 'POST',
    body: JSON.stringify(ticketData),
  });
}

export async function getMyCreatedTickets() {
  return apiFetch('/tickets/my-created');
}

export async function getMyAssignedTickets() {
  return apiFetch('/tickets/my');
}

export async function getUnassignedTickets() {
  return apiFetch('/tickets/unassigned');
}

export async function assignTicket(ticketId, engineerId) {
  return apiFetch(`/tickets/${ticketId}/assign`, {
    method: 'PUT',
    body: JSON.stringify({ engineer_id: engineerId }),
  });
}

export async function updateTicketStatus(ticketId, status, note) {
  return apiFetch(`/tickets/${ticketId}/status`, {
    method: 'PUT',
    body: JSON.stringify({ status, note }),
  });
}

export async function reopenTicket(ticketId, note) {
  return apiFetch(`/tickets/${ticketId}/reopen`, {
    method: 'PUT',
    body: JSON.stringify({ note }),
  });
}

export async function getCategories() {
  return apiFetch('/tickets/categories');
}

export async function getEngineers() {
  return apiFetch('/tickets/engineers');
}

// ========== FEEDBACK FUNCTIONS ==========

export async function submitFeedback(ticketId, rating, comment) {
  return apiFetch(`/tickets/${ticketId}/feedback`, {
    method: 'POST',
    body: JSON.stringify({ rating, comment }),
  });
}

// ========== DASHBOARD FUNCTIONS ==========

export async function getDashboardStats() {
  return apiFetch('/dashboard/stats');
}

export async function getSlaReport() {
  return apiFetch('/dashboard/sla-report');
}

export async function getTeamPerformance() {
  return apiFetch('/dashboard/team-performance');
}

// ========== HELPER FUNCTIONS ==========

export function findUserByEmail(email) {
  // This is for client-side user lookup from token data
  // In production, this would decode JWT or fetch from API
  const token = getAuthToken();
  if (!token) return null;
  
  try {
    // Decode JWT payload (base64)
    const payload = JSON.parse(atob(token.split('.')[1]));
    return {
      email: payload.sub,
      name: payload.name,
      role: payload.role,
    };
  } catch {
    return null;
  }
}
