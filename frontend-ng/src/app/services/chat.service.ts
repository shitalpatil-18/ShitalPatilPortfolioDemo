import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ChatResponse } from '../models';

const API_BASE = '/api';

interface ChatRequest {
  sessionId: string;
  message: string;
  preferences: string[];
}

@Injectable({ providedIn: 'root' })
export class ChatService {
  private http = inject(HttpClient);
  private headers = new HttpHeaders({
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
  });

  sendMessage(body: ChatRequest): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(`${API_BASE}/chat`, body, {
      headers: this.headers,
    });
  }

  clearSession(sessionId: string): Observable<void> {
    return this.http.delete<void>(
      `${API_BASE}/session/${sessionId}`,
      { headers: this.headers }
    );
  }
}
