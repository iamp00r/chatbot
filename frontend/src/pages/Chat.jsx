// ============================================================================
// Chat.jsx - 채팅 화면 (메시지 전송 + 소설체 렌더링)
// ============================================================================
// [핵심 변경] AI 답변의 *이탤릭 서사*와 줄바꿈을 올바르게 렌더링합니다.
// - *...* → <em>이탤릭체</em> (서사/나레이션 구분)
// - 빈 줄(\\n\\n) → 단락 구분 (<p> 태그)
// - "대사" → 일반 텍스트
// ============================================================================

import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../api';

// ============================================================================
// [유틸] 소설체 텍스트를 HTML로 변환하는 함수
// ============================================================================
// AI가 보내는 메시지에는 *이탤릭 서사*와 "대사"가 섞여 있습니다.
// 이 함수가 그것을 예쁘게 렌더링합니다.
//
// 입력: "*나는 천천히 걸어갔다.*\n\n\"안녕.\"\n\n*그의 눈동자가 흔들렸다.*"
// 출력: <em>나는 천천히 걸어갔다.</em> + <p>안녕.</p> + <em>그의 눈동자가...</em>
// ============================================================================
function formatNovelText(text) {
    if (!text) return '';

    // 1. 단락 분리 (빈 줄 기준)
    const paragraphs = text.split(/\n\n+/);

    return paragraphs.map((para, i) => {
        // 각 단락 내의 줄바꿈도 처리
        const lines = para.split(/\n/);

        return (
            <div key={i} className="mb-3">
                {lines.map((line, j) => {
                    const trimmed = line.trim();
                    if (!trimmed) return null;

                    // 2. *...* 패턴을 이탤릭으로 변환
                    //    전체가 *로 감싸진 경우: 서사 블록
                    if (trimmed.startsWith('*') && trimmed.endsWith('*')) {
                        return (
                            <p key={j} className="text-gray-300 italic leading-relaxed mb-1">
                                {trimmed.slice(1, -1)}
                            </p>
                        );
                    }

                    // 3. 부분적으로 *...*가 포함된 경우: 인라인 이탤릭 처리
                    if (trimmed.includes('*')) {
                        const parts = [];
                        // *...*를 찾아서 이탤릭 처리
                        const regex = /\*([^*]+)\*/g;
                        let lastIndex = 0;
                        let match;

                        while ((match = regex.exec(trimmed)) !== null) {
                            // *...* 앞의 일반 텍스트
                            if (match.index > lastIndex) {
                                parts.push(
                                    <span key={`t-${match.index}`}>
                                        {trimmed.slice(lastIndex, match.index)}
                                    </span>
                                );
                            }
                            // 이탤릭 부분
                            parts.push(
                                <em key={`e-${match.index}`} className="text-gray-300">
                                    {match[1]}
                                </em>
                            );
                            lastIndex = regex.lastIndex;
                        }
                        // 나머지 텍스트
                        if (lastIndex < trimmed.length) {
                            parts.push(
                                <span key={`r-${lastIndex}`}>
                                    {trimmed.slice(lastIndex)}
                                </span>
                            );
                        }

                        return (
                            <p key={j} className="leading-relaxed mb-1">
                                {parts}
                            </p>
                        );
                    }

                    // 4. "대사" (따옴표로 시작하는 줄) → 강조
                    if (trimmed.startsWith('"') || trimmed.startsWith('"') || trimmed.startsWith('「')) {
                        return (
                            <p key={j} className="text-white font-medium leading-relaxed mb-1">
                                {trimmed}
                            </p>
                        );
                    }

                    // 5. 일반 텍스트
                    return (
                        <p key={j} className="text-gray-300 leading-relaxed mb-1">
                            {trimmed}
                        </p>
                    );
                })}
            </div>
        );
    });
}


// ============================================================================
// Chat 컴포넌트
// ============================================================================
function Chat() {
    const { id: sessionId } = useParams();       // URL에서 채팅방 ID 추출
    const navigate = useNavigate();
    const [messages, setMessages] = useState([]);  // 메시지 목록
    const [input, setInput] = useState('');         // 입력창 텍스트
    const [loading, setLoading] = useState(false);  // AI 응답 대기 중
    const [sessionInfo, setSessionInfo] = useState(null); // 채팅방 정보
    const messagesEndRef = useRef(null);           // 자동 스크롤용 ref

    // --- 채팅방 입장 시 이전 대화 불러오기 ---
    useEffect(() => {
        fetchSession();
    }, [sessionId]);

    // --- 새 메시지가 추가되면 맨 아래로 스크롤 ---
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const fetchSession = async () => {
        try {
            const response = await api.get(`/chats/${sessionId}`);
            setSessionInfo(response.data);
            setMessages(response.data.messages || []);
        } catch (error) {
            console.error("채팅방 로딩 실패:", error);
            alert("채팅방을 불러오지 못했습니다.");
            navigate('/');
        }
    };

    // --- 메시지 전송 ---
    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!input.trim() || loading) return;

        const userMessage = input.trim();
        setInput('');
        setLoading(true);

        // 사용자 메시지를 즉시 화면에 표시 (낙관적 업데이트)
        const tempUserMsg = {
            id: Date.now(),
            role: 'user',
            content: userMessage,
            created_at: new Date().toISOString(),
        };
        setMessages(prev => [...prev, tempUserMsg]);

        try {
            // 서버에 메시지 전송 → AI 응답 수신
            const response = await api.post(`/chats/${sessionId}/messages`, {
                content: userMessage,
            });

            // AI 응답을 메시지 목록에 추가
            // (서버가 AI 메시지를 반환하므로, 사용자 메시지도 서버에 저장된 상태)
            setMessages(prev => [...prev, response.data]);
        } catch (error) {
            console.error("메시지 전송 실패:", error);
            // 에러 시 에러 메시지를 화면에 표시
            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: '*먼 곳을 바라보며 한동안 말이 없다.*\n\n"...미안, 방금 잠깐 멍때렸어. 다시 말해줄래?"',
                created_at: new Date().toISOString(),
            }]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-900 text-white flex flex-col">
            {/* --- 헤더 --- */}
            <header className="bg-gray-800 border-b border-gray-700 p-4 flex items-center">
                <button
                    onClick={() => navigate('/')}
                    className="mr-4 text-gray-400 hover:text-white transition text-xl"
                >
                    ←
                </button>
                <div>
                    <h1 className="text-lg font-bold">
                        {sessionInfo?.session_name || '채팅'}
                    </h1>
                    <p className="text-xs text-gray-500">
                        세션 #{sessionId}
                    </p>
                </div>
            </header>

            {/* --- 메시지 영역 --- */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.length === 0 && !loading && (
                    <div className="text-center text-gray-600 py-20">
                        <p className="text-2xl mb-2">💬</p>
                        <p>대화를 시작해보세요.</p>
                    </div>
                )}

                {messages.map((msg) => (
                    <div
                        key={msg.id}
                        className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                        <div
                            className={`max-w-2xl rounded-2xl px-5 py-3 ${msg.role === 'user'
                                    ? 'bg-blue-600 text-white rounded-br-sm'
                                    : 'bg-gray-800 text-gray-200 rounded-bl-sm border border-gray-700'
                                }`}
                        >
                            {/* [핵심] AI 메시지는 소설체 렌더링, 사용자 메시지는 일반 텍스트 */}
                            {msg.role === 'assistant' ? (
                                <div className="novel-text">
                                    {formatNovelText(msg.content)}
                                </div>
                            ) : (
                                <p className="whitespace-pre-wrap">{msg.content}</p>
                            )}

                            {/* 타임스탬프 */}
                            <div className={`text-xs mt-2 ${msg.role === 'user' ? 'text-blue-200' : 'text-gray-500'
                                }`}>
                                {new Date(msg.created_at).toLocaleTimeString('ko-KR', {
                                    hour: '2-digit',
                                    minute: '2-digit',
                                })}
                            </div>
                        </div>
                    </div>
                ))}

                {/* AI 타이핑 인디케이터 */}
                {loading && (
                    <div className="flex justify-start">
                        <div className="bg-gray-800 rounded-2xl rounded-bl-sm px-5 py-4 border border-gray-700">
                            <div className="flex space-x-1.5">
                                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                            </div>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* --- 입력창 --- */}
            <form onSubmit={handleSubmit} className="p-4 bg-gray-800 border-t border-gray-700">
                <div className="max-w-4xl mx-auto flex space-x-3">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="메시지를 입력하세요..."
                        disabled={loading}
                        className="flex-1 bg-gray-700 text-white rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 placeholder-gray-500"
                    />
                    <button
                        type="submit"
                        disabled={loading || !input.trim()}
                        className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white px-6 py-3 rounded-xl font-bold transition"
                    >
                        {loading ? '생성중...' : '전송'}
                    </button>
                </div>
            </form>
        </div>
    );
}

export default Chat;
